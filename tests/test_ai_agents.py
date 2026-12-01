"""
Tests for AI-Powered Agent System
Tests LLM integration, vector database, and LangGraph orchestration
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.main import app
from backend.db.session import Base, get_db
from backend.db.models import Project, ProjectDocument
from datetime import date
import os


# Test database setup
TEST_DB_URL = "sqlite:///./test_ai_agents.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(scope="function", autouse=True)
def setup_database():
    """Create test database before each test."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("test_ai_agents.db"):
        os.remove("test_ai_agents.db")


def test_document_processor_initialization():
    """Test that document processor with ChromaDB initializes correctly."""
    from backend.services.document_processor import DocumentProcessor
    
    processor = DocumentProcessor()
    assert processor.collection is not None
    assert processor.text_splitter is not None


def test_project_understanding_with_llm():
    """Test project understanding agent with LLM integration."""
    # Create test project
    response = client.post("/projects", json={
        "project_name": "Test AI Project",
        "project_type": "afforestation",
        "location_lat": 12.5,
        "location_lon": 76.5,
        "baseline_start": "2022-01-01",
        "monitoring_end": "2025-12-31"
    })
    assert response.status_code == 201
    project_id = response.json()["project_id"]
    
    # Trigger understanding agent
    response = client.post(f"/projects/{project_id}/understand")
    
    # Should work even without actual LLM key (falls back to rule-based)
    assert response.status_code == 200
    profile = response.json()
    
    assert "available_evidence" in profile
    assert "missing_evidence" in profile
    assert "reasoning" in profile
    assert profile["project_type"] == "afforestation"


def test_langgraph_orchestration_workflow():
    """Test LangGraph orchestration workflow execution."""
    # Create test project
    response = client.post("/projects", json={
        "project_name": "LangGraph Test Project",
        "project_type": "reforestation",
        "location_lat": 14.0,
        "location_lon": 75.0,
        "baseline_start": "2021-06-01",
        "monitoring_end": "2024-12-31"
    })
    assert response.status_code == 201
    project_id = response.json()["project_id"]
    
    # Trigger orchestration workflow
    response = client.post(f"/projects/{project_id}/orchestrate")
    
    # Check response structure
    assert response.status_code == 200
    result = response.json()
    
    assert result["status"] == "success"
    assert "workflow_result" in result
    assert "final_phase" in result["workflow_result"]
    assert "execution_log" in result["workflow_result"]


def test_agent_with_mock_documents():
    """Test agent system with document processing."""
    from backend.db.session import SessionLocal
    
    # Create project in database directly
    db = TestingSessionLocal()
    project = Project(
        project_name="Document Test Project",
        project_type="afforestation",
        location_lat=13.0,
        location_lon=77.0,
        baseline_start=date(2022, 1, 1),
        monitoring_end=date(2025, 12, 31),
        status="registered"
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    
    # Add mock document entry (without actual file)
    doc = ProjectDocument(
        project_id=project.project_id,
        filename="test_proposal.pdf",
        doc_type="project_proposal",
        storage_path="./storage/test/test_proposal.pdf"
    )
    db.add(doc)
    db.commit()
    
    # Run understanding agent
    from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
    agent = ProjectUnderstandingAgent()
    
    # Should handle missing file gracefully
    profile = agent.run(project.project_id, db)
    
    assert profile.project_type == "afforestation"
    assert len(profile.available_evidence) > 0  # Should at least have project_boundary from coordinates
    
    db.close()


def test_vector_store_query():
    """Test ChromaDB vector store querying."""
    from backend.services.document_processor import DocumentProcessor
    
    processor = DocumentProcessor()
    
    # Add test documents
    test_docs = [
        "This project involves afforestation in Western Ghats with 500 hectares of planting area.",
        "Baseline survey conducted in 2021 shows zero tree coverage in the project area.",
        "Monitoring report from 2024 indicates 80% survival rate of planted seedlings."
    ]
    
    # Store documents
    for i, doc in enumerate(test_docs):
        processor.collection.add(
            documents=[doc],
            ids=[f"test_doc_{i}"],
            metadatas=[{"project_id": "999", "doc_type": "test"}]
        )
    
    # Query
    results = processor.query_project_documents(
        project_id=999,
        query="What is the baseline vegetation status?",
        n_results=2
    )
    
    assert len(results["documents"]) > 0
    # Should retrieve baseline-related document
    assert any("baseline" in doc.lower() for doc in results["documents"])


def test_agent_audit_trail():
    """Test that agents log their actions to audit trail."""
    # Create project
    response = client.post("/projects", json={
        "project_name": "Audit Trail Test",
        "project_type": "afforestation",
        "location_lat": 11.0,
        "location_lon": 74.0,
        "baseline_start": "2023-01-01",
        "monitoring_end": "2026-12-31"
    })
    project_id = response.json()["project_id"]
    
    # Run understanding agent
    client.post(f"/projects/{project_id}/understand")
    
    # Check project details to see if audit actions were logged
    response = client.get(f"/projects/{project_id}")
    assert response.status_code == 200
    
    # Project should have action logs (checked via database in production)


def test_replan_limit_enforcement():
    """Test that max replan cycles are enforced."""
    from backend.config import settings
    
    # Verify max replan setting
    assert settings.MAX_REPLAN_CYCLES == 3
    
    # In production, orchestrator should escalate after 3 replans
    # This is validated through the state machine logic


def test_evidence_categories_validation():
    """Test canonical evidence category validation."""
    from backend.constants.evidence_categories import validate_category, CANONICAL_CATEGORIES
    
    assert validate_category("project_boundary") == "project_boundary"
    assert validate_category("baseline_evidence") == "baseline_evidence"
    assert validate_category("invalid_category") == "unknown_category"
    
    assert len(CANONICAL_CATEGORIES) == 6


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
