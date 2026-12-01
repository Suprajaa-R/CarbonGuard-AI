from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator

class ProjectCreate(BaseModel):
    project_name: str = Field(..., json_schema_extra={"example": "Kaveri River Basin Reforestation"})
    project_type: str = Field(..., json_schema_extra={"example": "reforestation"})
    location_lat: float = Field(..., json_schema_extra={"example": 12.2958})
    location_lon: float = Field(..., json_schema_extra={"example": 76.6394})
    baseline_start: date = Field(..., json_schema_extra={"example": "2022-01-01"})
    monitoring_end: date = Field(..., json_schema_extra={"example": "2025-12-31"})

    @field_validator("project_type")
    def validate_project_type(cls, v: str) -> str:
        allowed = {
            "afforestation",
            "reforestation",
            "mangrove_restoration",
            "seagrass_meadow",
            "salt_marsh",
            "coastal_wetland",
            "blue_carbon",
            "forest_conservation",
            "agroforestry",
        }
        v_clean = v.lower().strip()
        if v_clean not in allowed:
            raise ValueError(f"Project type must be one of: {sorted(allowed)}. Received '{v}'")
        return v_clean

class ProjectQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    include_ccn: bool = False

class ProjectDocumentResponse(BaseModel):
    doc_id: int
    project_id: int
    filename: str
    doc_type: str
    storage_path: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ProjectResponse(BaseModel):
    project_id: int
    project_name: str
    project_type: str
    location_lat: float
    location_lon: float
    baseline_start: date
    monitoring_end: date
    status: str
    replan_count: int
    created_at: datetime
    documents: List[ProjectDocumentResponse] = []

    model_config = ConfigDict(from_attributes=True)
