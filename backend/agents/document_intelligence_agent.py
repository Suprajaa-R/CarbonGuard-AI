"""
Document Intelligence Agent — Phase 6
Extracts text from PDFs and DOCX files, then applies deterministic rules to flag
potential inconsistencies across project documents.

Inconsistency Rules
-------------------
Rule A — Date Overlap  : A document date range overlaps <80 % of the registered project period.
Rule B — Coord Delta   : Location coordinates differ by >0.1° across documents.
Rule C — Activity Gap  : Monitoring report mentions no afforestation/reforestation
                         activity keywords while a proposal claims them.
"""

import json
import re
from datetime import date
from typing import List, Dict, Any, Optional

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None
from sqlalchemy.orm import Session

from backend.db.models import Project, ProjectDocument, EvidenceRecord, AgentAction
from backend.schemas.agent_outputs import DocumentAnalysisOutput
from backend.constants.evidence_categories import (
    PROJECT_DOCUMENTATION, MONITORING_EVIDENCE, BASELINE_EVIDENCE,
    LAND_DOCUMENTATION, PROJECT_BOUNDARY,
)


# ──────────────────────────────────────────────────────────────
# Helpers: text extraction
# ──────────────────────────────────────────────────────────────

def _extract_pdf_text(path: str) -> str:
    """Return all text from a PDF file; empty string on failure."""
    try:
        if PdfReader is None:
            return ""
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception as e:
        print(f"[DocIntelligence] PDF read error {path}: {e}")
        return ""


def _extract_docx_text(path: str) -> str:
    """Return all paragraph text from a DOCX file; empty string on failure."""
    try:
        if DocxDocument is None:
            return ""
        doc = DocxDocument(path)
        return "\n".join(p.text for p in doc.paragraphs).strip()
    except Exception as e:
        print(f"[DocIntelligence] DOCX read error {path}: {e}")
        return ""


def extract_text(path: str) -> str:
    """Auto-detect PDF vs DOCX and return extracted text."""
    if not path:
        return ""
    lower = path.lower()
    if lower.endswith(".pdf"):
        return _extract_pdf_text(path)
    if lower.endswith(".docx") or lower.endswith(".doc"):
        return _extract_docx_text(path)
    # Plain text fallback
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read().strip()
    except Exception:
        return ""


# ──────────────────────────────────────────────────────────────
# Helpers: date / coord / activity extraction
# ──────────────────────────────────────────────────────────────

_DATE_PATTERN = re.compile(
    r"\b(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})\b"   # YYYY-MM-DD / YYYY.MM.DD
    r"|\b(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{4})\b"   # DD-MM-YYYY
    r"|\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s+\d{1,2},\s+\d{4}\b",
    re.IGNORECASE,
)

_COORD_PATTERN = re.compile(
    r"lat(?:itude)?[:\s]+([+-]?\d+\.?\d*)[,;\s]+lon(?:gitude)?[:\s]+([+-]?\d+\.?\d*)",
    re.IGNORECASE,
)

_ACTIVITY_KEYWORDS = [
    "planting", "afforestation", "reforestation", "tree", "seedling",
    "vegetation", "canopy", "biomass", "carbon sequestration",
]

_YEAR_RANGE = re.compile(r"\b(20\d{2})\s*[-–—to]+\s*(20\d{2})\b")


def _extract_dates(text: str) -> List[str]:
    return [m.group(0) for m in _DATE_PATTERN.finditer(text)]


def _extract_year_ranges(text: str) -> List[tuple]:
    """Return list of (start_year, end_year) int tuples found in text."""
    pairs = []
    for m in _YEAR_RANGE.finditer(text):
        try:
            pairs.append((int(m.group(1)), int(m.group(2))))
        except ValueError:
            pass
    return pairs


def _extract_coords(text: str) -> List[tuple]:
    """Return (lat, lon) float pairs found in text."""
    pairs = []
    for m in _COORD_PATTERN.finditer(text):
        try:
            pairs.append((float(m.group(1)), float(m.group(2))))
        except ValueError:
            pass
    return pairs


def _extract_activities(text: str) -> List[str]:
    found = []
    low = text.lower()
    for kw in _ACTIVITY_KEYWORDS:
        if kw in low:
            found.append(kw)
    return found


# ──────────────────────────────────────────────────────────────
# Inconsistency rule implementations
# ──────────────────────────────────────────────────────────────

def _rule_a_date_overlap(
    baseline_start: date,
    monitoring_end: date,
    doc_texts: Dict[str, str],
) -> Optional[Dict[str, Any]]:
    """
    Flag each unique document year-range with <80% inclusive calendar-year
    overlap against the registered [baseline_start.year … monitoring_end.year] span.
    """
    span_start = baseline_start.year
    span_end = monitoring_end.year
    span_length = max(span_end - span_start + 1, 1)

    flags = []
    seen_ranges = set()
    for filename, text in doc_texts.items():
        for (yr_s, yr_e) in _extract_year_ranges(text):
            range_key = (filename, yr_s, yr_e)
            if range_key in seen_ranges:
                continue
            seen_ranges.add(range_key)

            overlap_start = max(yr_s, span_start)
            overlap_end = min(yr_e, span_end)
            overlap = max(overlap_end - overlap_start + 1, 0)
            pct = (overlap / span_length) * 100
            if pct < 80:
                flags.append({
                    "file": filename,
                    "doc_range": f"{yr_s}–{yr_e}",
                    "project_range": f"{span_start}–{span_end}",
                    "overlap_pct": round(pct, 1),
                })

    if flags:
        return {
            "rule": "A",
            "description": "Date range <80% overlap with project monitoring period",
            "details": flags,
        }
    return None


def _rule_b_coord_delta(
    project_lat: float,
    project_lon: float,
    doc_texts: Dict[str, str],
) -> Optional[Dict[str, Any]]:
    """
    Rule B: Flag if any in-document coordinate deviates >0.1° from registered coords.
    """
    flags = []
    for filename, text in doc_texts.items():
        for (lat, lon) in _extract_coords(text):
            delta_lat = abs(lat - project_lat)
            delta_lon = abs(lon - project_lon)
            if delta_lat > 0.1 or delta_lon > 0.1:
                flags.append({
                    "file": filename,
                    "doc_coords": f"({lat}, {lon})",
                    "registered_coords": f"({project_lat}, {project_lon})",
                    "delta_lat": round(delta_lat, 4),
                    "delta_lon": round(delta_lon, 4),
                })

    if flags:
        return {
            "rule": "B",
            "description": "Coordinate delta >0.1° vs registered project location",
            "details": flags,
        }
    return None


def _rule_c_activity_gap(doc_texts: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """
    Rule C: Flag if a document that looks like a monitoring report contains
    no recognised afforestation/reforestation activity keywords.
    """
    flags = []
    for filename, text in doc_texts.items():
        fname_lower = filename.lower()
        is_monitoring = "monitor" in fname_lower or "report" in fname_lower
        if is_monitoring:
            activities = _extract_activities(text)
            if not activities:
                flags.append({
                    "file": filename,
                    "reason": "Monitoring document mentions no afforestation/reforestation activity keywords",
                })

    if flags:
        return {
            "rule": "C",
            "description": "Monitoring report contains no recognised activity evidence",
            "details": flags,
        }
    return None


# ──────────────────────────────────────────────────────────────
# Agent class
# ──────────────────────────────────────────────────────────────

class DocumentIntelligenceAgent:
    """
    Phase 6 Agent — Document Intelligence
    Extracts structured information from uploaded project documents and applies
    three deterministic rules to surface potential inconsistencies.
    """

    AGENT_NAME = "document_intelligence_agent"

    def run(
        self,
        project_id: int,
        db: Session,
    ) -> List[DocumentAnalysisOutput]:
        project: Optional[Project] = (
            db.query(Project).filter(Project.project_id == project_id).first()
        )
        if not project:
            raise ValueError(f"Project {project_id} not found")

        documents: List[ProjectDocument] = (
            db.query(ProjectDocument)
            .filter(ProjectDocument.project_id == project_id)
            .all()
        )

        # ── Step 1: extract text from every document ────────────────────
        doc_texts: Dict[str, str] = {}
        outputs: List[DocumentAnalysisOutput] = []

        for doc in documents:
            text = extract_text(doc.storage_path or "")
            doc_texts[doc.filename] = text

            dates_found = _extract_dates(text)
            coords_found = _extract_coords(text)
            activities_found = _extract_activities(text)

            # Infer category from doc_type / filename
            inferred_cat = _infer_category(doc.doc_type or "", doc.filename or "")

            outputs.append(DocumentAnalysisOutput(
                doc_id=doc.doc_id,
                filename=doc.filename,
                doc_type=doc.doc_type or "other",
                dates_extracted=[str(d) for d in dates_found],
                locations_extracted=[str(c) for c in coords_found],
                activities_extracted=activities_found,
                inconsistencies_flagged=[],          # filled below
                category_inferred=inferred_cat,
            ))

        # ── Step 2: apply rules across all documents ─────────────────────
        all_flags: List[Dict[str, Any]] = []

        flag_a = _rule_a_date_overlap(
            project.baseline_start,
            project.monitoring_end,
            doc_texts,
        )
        if flag_a:
            all_flags.append(flag_a)

        flag_b = _rule_b_coord_delta(
            project.location_lat,
            project.location_lon,
            doc_texts,
        )
        if flag_b:
            all_flags.append(flag_b)

        flag_c = _rule_c_activity_gap(doc_texts)
        if flag_c:
            all_flags.append(flag_c)

        # Attach flags to first document output (project-level flags)
        if outputs and all_flags:
            outputs[0].inconsistencies_flagged = all_flags

        # ── Step 3: write evidence records for each processed document ────
        for out in outputs:
            evidence = EvidenceRecord(
                project_id=project_id,
                category=out.category_inferred,
                source_agent=self.AGENT_NAME,
                status="POTENTIAL_INCONSISTENCY" if out.inconsistencies_flagged else "available",
                details=out.model_dump(),
            )
            db.add(evidence)

        # ── Step 4: audit log ─────────────────────────────────────────────
        action = AgentAction(
            project_id=project_id,
            agent_name=self.AGENT_NAME,
            action_type="analyze_documents",
            input_summary=f"Processed {len(documents)} document(s)",
            output_summary=json.dumps({
                "documents_analyzed": len(documents),
                "inconsistency_flags": len(all_flags),
                "rules_triggered": [f["rule"] for f in all_flags],
            }),
            reason=(
                "Deterministic document analysis: extracted dates, coordinates, "
                "activities, and applied rules A/B/C for inconsistency detection."
            ),
            status="success",
        )
        db.add(action)
        db.commit()

        return outputs


# ──────────────────────────────────────────────────────────────
# Utility: category inference (mirrors Phase 4 rule-based logic)
# ──────────────────────────────────────────────────────────────

def _infer_category(doc_type: str, filename: str) -> str:
    dtype = doc_type.lower()
    fname = filename.lower()
    if "proposal" in dtype or "proposal" in fname or "project" in dtype:
        return PROJECT_DOCUMENTATION
    if "monitoring" in dtype or "monitoring" in fname or "report" in dtype:
        return MONITORING_EVIDENCE
    if "baseline" in dtype or "baseline" in fname:
        return BASELINE_EVIDENCE
    if "land" in dtype or "land" in fname or "deed" in fname or "ownership" in fname:
        return LAND_DOCUMENTATION
    if "boundary" in dtype or "boundary" in fname or "coords" in fname:
        return PROJECT_BOUNDARY
    return "unknown_category"
