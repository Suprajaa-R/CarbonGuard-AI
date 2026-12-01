import pytest
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.db.session import Base
from backend.db.models import (
    Project, ProjectDocument, EvidenceRecord, AgentAction, ValidationResult, Report, HumanFeedback
)
from backend.constants.evidence_categories import LAND_DOCUMENTATION, validate_category, UNKNOWN_CATEGORY

# Use in-memory SQLite for db unit tests
TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def db_session():
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

def test_canonical_category_validation():
    assert validate_category(LAND_DOCUMENTATION) == "land_documentation"
    assert validate_category("random_invalid_category") == UNKNOWN_CATEGORY

def test_crud_all_entities(db_session):
    # 1. Create Project
    project = Project(
        project_name="Test Afforestation Project",
        project_type="afforestation",
        location_lat=12.345,
        location_lon=76.543,
        baseline_start=date(2023, 1, 1),
        monitoring_end=date(2025, 12, 31),
        status="registered"
    )
    db_session.add(project)
    db_session.commit()
    assert project.project_id is not None

    p_id = project.project_id

    # 2. ProjectDocument
    doc = ProjectDocument(
        project_id=p_id,
        filename="land_deed.pdf",
        doc_type="land_documentation",
        storage_path=f"/storage/{p_id}/land_deed.pdf"
    )
    db_session.add(doc)

    # 3. EvidenceRecord
    evidence = EvidenceRecord(
        project_id=p_id,
        category=LAND_DOCUMENTATION,
        source_agent="document_agent",
        status="available",
        details={"verified": True}
    )
    db_session.add(evidence)

    # 4. AgentAction (Audit Trail)
    action = AgentAction(
        project_id=p_id,
        agent_name="document_agent",
        action_type="extract_land_deed",
        input_summary="land_deed.pdf",
        output_summary="Extracted ownership details",
        reason="Initial document parsing",
        status="success"
    )
    db_session.add(action)

    # 5. ValidationResult
    val = ValidationResult(
        project_id=p_id,
        evidence_score=85.0,
        missing_categories=[],
        inconsistency_flags=[]
    )
    db_session.add(val)

    # 6. Report
    report = Report(
        project_id=p_id,
        content="# MRV Verification Report\nScore: 85%"
    )
    db_session.add(report)

    # 7. HumanFeedback
    feedback = HumanFeedback(
        project_id=p_id,
        reviewer="Auditor Alice",
        decision="approve",
        comments="All evidence complete."
    )
    db_session.add(feedback)

    db_session.commit()

    # Query back & verify
    fetched_p = db_session.query(Project).filter_by(project_id=p_id).first()
    assert fetched_p is not None
    assert fetched_p.project_name == "Test Afforestation Project"
    assert len(fetched_p.documents) == 1
    assert fetched_p.documents[0].filename == "land_deed.pdf"
    assert len(fetched_p.evidence) == 1
    assert fetched_p.evidence[0].category == "land_documentation"
    assert len(fetched_p.actions) == 1
    assert fetched_p.actions[0].reason == "Initial document parsing"
    assert len(fetched_p.validations) == 1
    assert fetched_p.validations[0].evidence_score == 85.0
    assert len(fetched_p.reports) == 1
    assert len(fetched_p.feedback) == 1
    assert fetched_p.feedback[0].decision == "approve"
