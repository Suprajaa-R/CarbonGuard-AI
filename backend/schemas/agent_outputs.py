from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class ProjectProfileOutput(BaseModel):
    project_type: str = Field(..., description="afforestation or reforestation")
    monitoring_period_start: str
    monitoring_period_end: str
    available_evidence: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    reasoning: str = ""

    model_config = ConfigDict(from_attributes=True)

class DocumentAnalysisOutput(BaseModel):
    doc_id: int
    filename: str
    doc_type: str
    dates_extracted: List[str] = Field(default_factory=list)
    locations_extracted: List[str] = Field(default_factory=list)
    activities_extracted: List[str] = Field(default_factory=list)
    inconsistencies_flagged: List[Dict[str, Any]] = Field(default_factory=list)
    category_inferred: str

    model_config = ConfigDict(from_attributes=True)

class SatelliteAnalysisOutput(BaseModel):
    project_id: int
    latitude: float
    longitude: float
    buffer_meters: int = 500
    baseline_ndvi: float
    monitoring_ndvi: float
    ndvi_change: float
    cloud_coverage_pct: float
    source: str  # "mock" or "gee"
    is_mock: bool
    interpretation_note: str

    model_config = ConfigDict(from_attributes=True)
