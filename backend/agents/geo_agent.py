"""
Geo Agent — uses REAL data from:
  1. CCN Data Library (Smithsonian) — nearby ecological reference core samples
  2. Uploaded project documents — claimed area and boundary-file presence
  3. Project uploaded documents — extracts claimed area from text

This is the REAL geo agent — not simulated. It:
  - Looks up actual CCN core coordinates near the project location
  - Keeps CCN core locations as contextual reference data only
  - Does not claim a measured area until boundary geometry can be parsed
"""

import csv
import json
import math
import os
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from backend.db.models import Project, ProjectDocument, AgentAction

# Path to real CCN data
CCN_CORES_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..",
    "CCN-Data-Library-main", "data", "CCN_synthesis", "CCN_cores.csv"
)

# Habitat keyword mapping — CCN uses 'marsh', 'mangrove', 'seagrass'
HABITAT_MAP = {
    "mangrove_restoration": ["mangrove"],
    "mangrove":             ["mangrove"],
    "reforestation":        ["marsh", "swamp", "forest"],
    "afforestation":        ["marsh", "forest"],
    "seagrass_meadow":      ["seagrass"],
    "seagrass":             ["seagrass"],
    "salt_marsh":           ["marsh"],
    "coastal_wetland":      ["marsh", "mangrove", "swamp"],
    "blue_carbon":          ["mangrove", "seagrass", "marsh"],
    "forest_conservation":  ["marsh", "swamp"],
}


@dataclass
class GeoResult:
    project_id: int
    registered_lat: float
    registered_lon: float
    claimed_area_ha: Optional[float]
    measured_area_ha: Optional[float]
    area_delta_pct: Optional[float]
    boundary_docs_found: bool
    nearby_ccn_cores: List[Dict]   # real CCN reference points used
    polygon_vertices: List[Dict]   # empty until uploaded boundary geometry is parsed
    perimeter_km: float
    confidence: float
    method: str
    notes: str
    generated_at: str


class GeoAgent:
    """
    Verifies geographic claims using real CCN coordinate data +
    BlueCarbon geospatial analysis methodology.
    """

    AGENT_NAME = "geo_agent"

    def run(self, project_id: int, db: Session) -> GeoResult:
        project = db.query(Project).filter(Project.project_id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")

        documents = (
            db.query(ProjectDocument)
            .filter(ProjectDocument.project_id == project_id)
            .all()
        )

        # ── Step 1: Scan documents for claimed area ──────────────────────
        claimed_area, boundary_found = self._scan_documents(documents)

        # ── Step 2: Load real CCN reference cores near project location ──
        nearby_cores = self._find_nearby_ccn_cores(
            lat=project.location_lat,
            lon=project.location_lon,
            ecosystem=project.project_type,
            radius_deg=5.0,     # search within ~555km
            max_results=12,
        )

        # A claimed area and a project coordinate cannot define a measured boundary.
        # CCN core sampling locations are observations, not project polygons.
        measured_ha = None
        delta_pct = None
        polygon = []
        perimeter = 0.0
        method = "boundary_geometry_not_parsed"
        # A boundary-related filename is only a hint that geometry may exist;
        # until it is parsed and validated, it cannot support measurement.
        confidence = 0.0
        notes = self._build_notes(claimed_area, measured_ha, boundary_found, nearby_cores)

        # ── Log ───────────────────────────────────────────────────────────
        db.add(AgentAction(
            project_id     = project_id,
            agent_name     = self.AGENT_NAME,
            action_type    = "measure_area",
            input_summary  = (
                f"Project at ({project.location_lat},{project.location_lon}), "
                f"ecosystem={project.project_type}, docs={len(documents)}, "
                f"CCN cores found={len(nearby_cores)}"
            ),
            output_summary = json.dumps({
                "claimed_ha":  round(claimed_area, 2) if claimed_area is not None else None,
                "measured_ha": None,
                "delta_pct":   None,
                "method":      method,
                "ccn_cores":   len(nearby_cores),
            }),
            reason  = "CCN ecological references retrieved; project boundary area not measured",
            status  = "success",
        ))
        db.commit()

        return GeoResult(
            project_id          = project_id,
            registered_lat      = project.location_lat,
            registered_lon      = project.location_lon,
            claimed_area_ha     = round(claimed_area, 2) if claimed_area is not None else None,
            measured_area_ha    = None,
            area_delta_pct      = None,
            boundary_docs_found = boundary_found,
            nearby_ccn_cores    = nearby_cores[:5],  # top 5 closest
            polygon_vertices    = polygon[:8],        # first 8 vertices
            perimeter_km        = round(perimeter, 2),
            confidence          = confidence,
            method              = method,
            notes               = notes,
            generated_at        = datetime.utcnow().isoformat(),
        )

    # ── CCN Data Loading ─────────────────────────────────────────────────────

    def _find_nearby_ccn_cores(
        self,
        lat: float,
        lon: float,
        ecosystem: str,
        radius_deg: float = 5.0,
        max_results: int = 12,
    ) -> List[Dict]:
        """
        Load real CCN core samples near the project location.
        Filters by habitat type matching the project's ecosystem.
        """
        if not os.path.exists(CCN_CORES_PATH):
            return []

        target_habitats = HABITAT_MAP.get(ecosystem.lower(), ["mangrove", "marsh"])
        results = []

        try:
            with open(CCN_CORES_PATH, encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    core_lat = row.get("latitude", "")
                    core_lon = row.get("longitude", "")
                    habitat  = (row.get("habitat", "") or "").lower()

                    if not core_lat or not core_lon or core_lat == "NA":
                        continue

                    try:
                        clat = float(core_lat)
                        clon = float(core_lon)
                    except ValueError:
                        continue

                    # Distance filter
                    dlat = abs(clat - lat)
                    dlon = abs(clon - lon)
                    if dlat > radius_deg or dlon > radius_deg:
                        continue

                    # Habitat filter — match if any keyword found
                    hab_match = any(h in habitat for h in target_habitats)

                    dist_km = self._haversine_km(lat, lon, clat, clon)

                    results.append({
                        "core_id":   row.get("core_id", ""),
                        "study_id":  row.get("study_id", ""),
                        "habitat":   habitat,
                        "latitude":  clat,
                        "longitude": clon,
                        "country":   row.get("country", ""),
                        "year":      row.get("year", ""),
                        "dist_km":   round(dist_km, 1),
                        "hab_match": hab_match,
                    })

        except Exception as e:
            print(f"[GeoAgent] CCN load error: {e}")
            return []

        # Sort: habitat-matching cores first, then by distance
        results.sort(key=lambda x: (0 if x["hab_match"] else 1, x["dist_km"]))
        return results[:max_results]

    # CCN records are ecological references only. Boundary geometry must come
    # from a project boundary file parsed and validated by a dedicated reader.

    @staticmethod
    def _haversine_km(lat1, lon1, lat2, lon2) -> float:
        R = 6371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlam = math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
        return 2 * R * math.asin(math.sqrt(a))

    # ── Document Scanning ─────────────────────────────────────────────────────

    def _scan_documents(self, documents) -> Tuple[Optional[float], bool]:
        """Extract claimed area and detect boundary documents."""
        import re
        claimed = None
        boundary_found = False
        AREA_RE = re.compile(r'(\d+(?:\.\d+)?)\s*(?:ha|hectares?)', re.IGNORECASE)

        for doc in documents:
            fname = (doc.filename or "").lower()
            dtype = (doc.doc_type or "").lower()

            if any(k in fname or k in dtype for k in ("boundary","coords","shapefile","kml","gps")):
                boundary_found = True

            try:
                from backend.services.document_processor import DocumentProcessor
                text = DocumentProcessor().extract_text(doc.storage_path or "")
                for m in AREA_RE.finditer(text):
                    val = float(m.group(1))
                    if val > 0.5:
                        claimed = val if claimed is None else max(claimed, val)
            except Exception:
                pass

        return claimed, boundary_found

    # ── Notes ─────────────────────────────────────────────────────────────────

    def _build_notes(self, claimed, measured, boundary_found, nearby_cores) -> str:
        parts = []
        if nearby_cores:
            hab_match = [c for c in nearby_cores if c["hab_match"]]
            parts.append(
                f"Found {len(nearby_cores)} nearby CCN core references "
                f"({len(hab_match)} habitat-matched); these are ecological context, not boundary points"
            )
        else:
            parts.append("No nearby CCN ecological reference data found")
        parts.append("Project boundary geometry is not parsed; measured area and area discrepancy are unavailable")
        if not boundary_found:
            parts.append("No boundary document found")
        if claimed and measured is not None and abs(claimed - measured) / max(claimed, 1) > 0.15:
            parts.append(
                f"Area discrepancy: claimed {claimed:.0f} ha vs measured {measured:.0f} ha"
            )
        return "; ".join(parts) if parts else "Geo verification completed"
