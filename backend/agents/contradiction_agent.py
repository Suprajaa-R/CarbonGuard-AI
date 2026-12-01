"""
Contradiction Agent — Document and Real-Imagery Review
======================================================
Checks document-intelligence flags and vegetation decline from real imagery.
It does not compare claimed project hectares to an image patch.
"""

import json
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from backend.db.models import Project, AgentAction, EvidenceRecord
from backend.agents.satellite_agent import SatelliteResult
from backend.schemas.agent_outputs import DocumentAnalysisOutput


@dataclass
class ContradictionReport:
    project_id: int
    has_conflicts: bool
    conflict_count: int
    conflicts: List[Dict[str, Any]]
    consistency_score: float
    status: str  # "consistent" | "conflict_detected" | "critical_mismatch"
    generated_at: str


class ContradictionAgent:
    """
    Summarizes document-intelligence conflicts and decline flags from real satellite
    imagery. Claimed hectares are not compared with a coordinate-centered image patch.
    """

    AGENT_NAME = "contradiction_agent"

    def run(
        self,
        project_id: int,
        db: Session,
        doc_outputs: List[DocumentAnalysisOutput] = None,
        satellite_res: Optional[SatelliteResult] = None,
    ) -> ContradictionReport:

        project = db.query(Project).filter(Project.project_id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")

        conflicts = []

        # ── 1. Check Document Inconsistencies (Rules A, B, C) ────────────────
        if doc_outputs:
            for doc_out in doc_outputs:
                if doc_out.inconsistencies_flagged:
                    for flag in doc_out.inconsistencies_flagged:
                        conflicts.append({
                            "type": "DOCUMENT_INCONSISTENCY",
                            "rule": flag.get("rule", "UNKNOWN"),
                            "severity": "HIGH",
                            "description": flag.get("description", "Inconsistency found in document"),
                            "details": flag.get("details", []),
                        })

        # Sentinel-2 observations are centered on the registered point until a
        # validated project polygon is available. A decline is only a review
        # candidate, never proof of project-level loss or claimed-area mismatch.
        if satellite_res and satellite_res.data_source == "sentinel2_statistics_api":
            if "POTENTIAL_VEGETATION_DECLINE_REVIEW" in satellite_res.flags:
                conflicts.append({
                    "type": "VEGETATION_DECLINE_CANDIDATE",
                    "severity": "MEDIUM",
                    "description": "Mean NDVI is lower in the later coordinate-buffer observation window; validate season and project boundary before interpreting.",
                })

        # ── 3. Calculate Overall Evidence & Consistency Score ─────────────────
        has_conflicts = len(conflicts) > 0
        base_score = 100.0

        for c in conflicts:
            sev = c.get("severity", "MEDIUM")
            if sev == "CRITICAL":
                base_score -= 30.0
            elif sev == "HIGH":
                base_score -= 15.0
            else:
                base_score -= 5.0

        consistency_score = max(0.0, min(100.0, base_score))

        if consistency_score >= 80.0 and not has_conflicts:
            status = "consistent"
        elif consistency_score >= 50.0:
            status = "conflict_detected"
        else:
            status = "critical_mismatch"

        # ── 4. Log Audit Trail ───────────────────────────────────────────────
        db.add(AgentAction(
            project_id=project_id,
            agent_name=self.AGENT_NAME,
            action_type="cross_check_evidence",
            input_summary=f"Checked {len(doc_outputs or [])} docs and real satellite results when available",
            output_summary=json.dumps({
                "has_conflicts": has_conflicts,
                "conflict_count": len(conflicts),
                "consistency_score": round(consistency_score, 1),
                "status": status,
            }),
            reason="Multi-agent evidence cross-validation and contradiction identification",
            status="success",
        ))
        db.commit()

        return ContradictionReport(
            project_id=project_id,
            has_conflicts=has_conflicts,
            conflict_count=len(conflicts),
            conflicts=conflicts,
            consistency_score=round(consistency_score, 1),
            status=status,
            generated_at=datetime.utcnow().isoformat(),
        )
