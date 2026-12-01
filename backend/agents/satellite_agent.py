"""Retrieve real Sentinel-2 L2A NDVI summaries through Copernicus Data Space.

The observation is a coordinate-buffer site indicator, not a project-boundary
measurement. Missing credentials or imagery produces an explicit unavailable result;
the agent never manufactures NDVI values.
"""

import json
from dataclasses import dataclass
from typing import Dict, Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from backend.db.models import Project, AgentAction
from backend.config import settings
from backend.services.sentinel2_service import Sentinel2Fetcher


@dataclass
class SatelliteResult:
    project_id: int
    lat: float
    lon: float
    baseline_ndvi: Optional[float]
    monitoring_ndvi: Optional[float]
    ndvi_change: Optional[float]
    detected_change_ha: Optional[float]  # unavailable until imagery is clipped to validated project geometry
    claimed_area_ha: float      # what the project claims
    area_match_pct: Optional[float]  # unavailable until imagery is clipped to validated project geometry
    vegetation_health: str      # INCREASED / STABLE / DECREASED / UNAVAILABLE
    confidence: Optional[float]
    data_source: str            # "sentinel2_statistics_api" | "unavailable"
    flags: List[str]
    availability_reason: Optional[str]
    observation_metadata: Dict
    generated_at: str


class SatelliteAgent:
    """
    Retrieves cloud-filtered Sentinel-2 observations for a coordinate buffer.
    """

    AGENT_NAME = "satellite_agent"

    def __init__(self):
        self.fetcher = Sentinel2Fetcher(
            client_id=settings.SENTINEL_HUB_CLIENT_ID,
            client_secret=settings.SENTINEL_HUB_CLIENT_SECRET,
        )

    def run(
        self,
        project_id: int,
        db: Session,
        claimed_area_ha: float = 0.0,
    ) -> SatelliteResult:

        project = db.query(Project).filter(Project.project_id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")

        lat = project.location_lat
        lon = project.location_lon
        p_type = project.project_type or "reforestation"

        baseline_start = project.baseline_start.isoformat() if project.baseline_start else None
        monitoring_end = project.monitoring_end.isoformat() if project.monitoring_end else None
        if not baseline_start or not monitoring_end:
            return self._unavailable_result(
                project_id, db, lat, lon, claimed_area_ha,
                "Project baseline and monitoring dates are required for a comparable observation.",
            )

        try:
            analysis_res = self.fetcher.get_ndvi_statistics(
                lat=lat,
                lon=lon,
                baseline_date=baseline_start,
                monitoring_date=monitoring_end,
                buffer_m=settings.SATELLITE_BUFFER_METERS,
            )
        except Exception as exc:
            return self._unavailable_result(
                project_id, db, lat, lon, claimed_area_ha, str(exc)
            )

        baseline_ndvi = round(float(analysis_res["baseline_ndvi_mean"]), 4)
        monitoring_ndvi = round(float(analysis_res["monitoring_ndvi_mean"]), 4)
        ndvi_change = round(monitoring_ndvi - baseline_ndvi, 4)
        data_source = "sentinel2_statistics_api"
        health = self._health_label(ndvi_change)
        confidence = None  # NDVI statistics are not a calibrated confidence estimate.
        flags = ["SITE_CONTEXT_ONLY_NOT_PROJECT_BOUNDARY"]
        if ndvi_change < -0.05:
            flags.append("POTENTIAL_VEGETATION_DECLINE_REVIEW")

        # ── Step 3: Record Audit Trail ─────────────────────────────────────────
        db.add(AgentAction(
            project_id=project_id,
            agent_name=self.AGENT_NAME,
            action_type="ndvi_analysis",
            input_summary=f"Type: {p_type}, Coords: ({lat}, {lon}), Claimed: {claimed_area_ha} ha, Source: {data_source}",
            output_summary=json.dumps({
                "baseline_ndvi": baseline_ndvi,
                "monitoring_ndvi": monitoring_ndvi,
                "ndvi_change": ndvi_change,
                "vegetation_health": health,
                "data_source": data_source,
                "flags": flags,
                "observation_metadata": analysis_res,
            }),
            reason=f"Satellite analysis completed using data source: {data_source}",
            status="success",
        ))
        db.commit()

        return SatelliteResult(
            project_id=project_id,
            lat=lat,
            lon=lon,
            baseline_ndvi=baseline_ndvi,
            monitoring_ndvi=monitoring_ndvi,
            ndvi_change=ndvi_change,
            detected_change_ha=None,
            claimed_area_ha=claimed_area_ha,
            area_match_pct=None,
            vegetation_health=health,
            confidence=confidence,
            data_source=data_source,
            flags=flags,
            availability_reason=None,
            observation_metadata=analysis_res,
            generated_at=datetime.utcnow().isoformat(),
        )

    def _unavailable_result(
        self, project_id: int, db: Session, lat: float, lon: float,
        claimed_area_ha: float, reason: str,
    ) -> SatelliteResult:
        message = reason or "Sentinel-2 observation unavailable."
        db.add(AgentAction(
            project_id=project_id,
            agent_name=self.AGENT_NAME,
            action_type="ndvi_analysis",
            input_summary=f"Type: unavailable, Coords: ({lat}, {lon}), Source: Copernicus Data Space",
            output_summary=json.dumps({
                "data_source": "unavailable",
                "availability_reason": message,
            }),
            reason="No satellite values were produced because real observations were unavailable.",
            status="unavailable",
        ))
        db.commit()
        return SatelliteResult(
            project_id=project_id,
            lat=lat,
            lon=lon,
            baseline_ndvi=None,
            monitoring_ndvi=None,
            ndvi_change=None,
            detected_change_ha=None,
            claimed_area_ha=claimed_area_ha,
            area_match_pct=None,
            vegetation_health="UNAVAILABLE",
            confidence=None,
            data_source="unavailable",
            flags=["SATELLITE_DATA_UNAVAILABLE"],
            availability_reason=message,
            observation_metadata={},
            generated_at=datetime.utcnow().isoformat(),
        )

    def _health_label(self, ndvi_change: float) -> str:
        if ndvi_change >= 0.05:
            return "INCREASED"
        if ndvi_change <= -0.05:
            return "DECREASED"
        return "STABLE"
