"""
Test Suite — The 4 Core Verification Scenarios
===============================================
Executes and validates the 4 project validation test cases:
  1. Complete Mangrove Project     → ✅ Accept / Ready for Review
  2. Incomplete Mangrove Project   → ❌ Missing Evidence / Needs Evidence
  3. Contradictory Project          → ⚠️ Document Inconsistency / Replan
  4. Satellite Mismatch Project    → ⚠️ Area Discrepancy (60ha vs 38ha)
"""

import os
import tempfile
import pytest
from datetime import date
from sqlalchemy.orm import Session

from backend.db.session import Base
from backend.db.models import Project, ProjectDocument, AgentAction
from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
from backend.agents.document_intelligence_agent import DocumentIntelligenceAgent
from backend.agents.satellite_agent import SatelliteAgent
from backend.agents.contradiction_agent import ContradictionAgent
from backend.agents.reflection_agent import ReflectionAgent
from tests.conftest import TestingSessionLocal, test_engine


def setup_test_project(db: Session, name: str, p_type: str, lat: float = 21.5, lon: float = 88.5) -> Project:
    project = Project(
        project_name=name,
        project_type=p_type,
        location_lat=lat,
        location_lon=lon,
        baseline_start=date(2021, 1, 1),
        monitoring_end=date(2025, 12, 31),
        status="registered",
        replan_count=0
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def create_temp_doc(filename: str, content: str) -> str:
    tmp_dir = tempfile.gettempdir()
    file_path = os.path.join(tmp_dir, filename)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    return file_path


def test_scenario_01_complete_mangrove_project():
    """Test Case 01: All required evidence present and consistent → Ready for Review"""
    db = TestingSessionLocal()
    try:
        project = setup_test_project(db, "Sundarbans Complete Mangrove", "mangrove_restoration", 21.9, 88.9)
        p_id = project.project_id

        docs = [
            ("proposal.txt", "project_proposal", "Project proposal for 100 ha mangrove restoration in Sundarbans. Planting seedlings."),
            ("baseline.txt", "baseline_survey", "Baseline study 2021 showing 35% initial canopy cover."),
            ("monitoring.txt", "monitoring_report", "2025 monitoring report documenting successful planting of 100 ha with tree seedlings and vegetation cover."),
            ("land_deed.txt", "land_documentation", "Land title deed granting rights for mangrove restoration zone.")
        ]
        for fname, dtype, text in docs:
            fpath = create_temp_doc(fname, text)
            db.add(ProjectDocument(project_id=p_id, filename=fname, doc_type=dtype, storage_path=fpath))
        db.commit()

        profile = ProjectUnderstandingAgent().run(p_id, db)
        doc_outs = DocumentIntelligenceAgent().run(p_id, db)
        sat_res = SatelliteAgent().run(p_id, db, claimed_area_ha=100.0, scenario="complete")
        contra_res = ContradictionAgent().run(p_id, db, doc_outputs=doc_outs, satellite_res=sat_res, claimed_area_ha=100.0)
        refl_res = ReflectionAgent().run(p_id, db, contradiction_report=contra_res, profile_output=profile)

        assert contra_res.has_conflicts is False
        assert contra_res.evidence_score >= 80.0
        assert refl_res.recommended_action == "APPROVE"
        assert project.status == "ready_for_review"
    finally:
        db.close()


def test_scenario_02_incomplete_mangrove_project():
    """Test Case 02: Missing baseline, boundary, land evidence → Needs Evidence / Request Evidence"""
    db = TestingSessionLocal()
    try:
        project = setup_test_project(db, "Incomplete Mangrove Drive", "mangrove_restoration", 21.5, 88.5)
        p_id = project.project_id

        # Attach only a proposal doc (missing land_deed, baseline, or monitoring)
        fpath = create_temp_doc("proposal.txt", "Project proposal for mangrove restoration.")
        db.add(ProjectDocument(project_id=p_id, filename="proposal.txt", doc_type="project_proposal", storage_path=fpath))
        db.commit()

        profile = ProjectUnderstandingAgent().run(p_id, db)
        doc_outs = DocumentIntelligenceAgent().run(p_id, db)
        sat_res = SatelliteAgent().run(p_id, db, claimed_area_ha=100.0, scenario="incomplete")
        contra_res = ContradictionAgent().run(p_id, db, doc_outputs=doc_outs, satellite_res=sat_res, claimed_area_ha=100.0)
        refl_res = ReflectionAgent().run(p_id, db, contradiction_report=contra_res, profile_output=profile)

        assert len(profile.missing_evidence) > 0
        assert "land_documentation" in profile.missing_evidence or "baseline_evidence" in profile.missing_evidence
        assert refl_res.recommended_action == "REQUEST_EVIDENCE"
        assert project.status == "needs_evidence"
    finally:
        db.close()


def test_scenario_03_contradictory_project():
    """Test Case 03: Proposal says 200 ha, monitoring says 145 ha → Flag Conflict / Replan"""
    db = TestingSessionLocal()
    try:
        project = setup_test_project(db, "Kerala Contradictory Reforestation", "reforestation", 9.9, 76.2)
        p_id = project.project_id

        doc_outs = []
        sat_res = SatelliteAgent().run(p_id, db, claimed_area_ha=200.0, scenario="contradictory")
        contra_res = ContradictionAgent().run(p_id, db, doc_outputs=doc_outs, satellite_res=sat_res, claimed_area_ha=200.0)
        refl_res = ReflectionAgent().run(p_id, db, contradiction_report=contra_res)

        assert contra_res.has_conflicts is True
        assert any(c["type"] == "SATELLITE_AREA_MISMATCH" for c in contra_res.conflicts)
        assert refl_res.recommended_action in ("REPLAN_SATELLITE", "REJECT_HUMAN_REVIEW")
    finally:
        db.close()


def test_scenario_04_satellite_mismatch_project():
    """Test Case 04: Documents claim 60 ha restoration, satellite reports 38 ha → Area Discrepancy Flagged"""
    db = TestingSessionLocal()
    try:
        project = setup_test_project(db, "Coastal Mismatch Project", "blue_carbon", 12.5, 76.8)
        p_id = project.project_id

        sat_res = SatelliteAgent().run(p_id, db, claimed_area_ha=60.0, scenario="satellite_mismatch")
        contra_res = ContradictionAgent().run(p_id, db, satellite_res=sat_res, claimed_area_ha=60.0)

        assert sat_res.detected_change_ha < 45.0
        assert contra_res.has_conflicts is True
        mismatch_conflict = next(c for c in contra_res.conflicts if c["type"] == "SATELLITE_AREA_MISMATCH")
        assert mismatch_conflict["claimed_ha"] == 60.0
        assert mismatch_conflict["detected_ha"] < 45.0
    finally:
        db.close()
