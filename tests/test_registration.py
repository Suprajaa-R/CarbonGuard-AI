import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.db.models import AgentAction
from tests.conftest import TestingSessionLocal

client = TestClient(app)

def test_create_project_success():
    payload = {
        "project_name": "Nilgiri Hills Reforestation",
        "project_type": "reforestation",
        "location_lat": 11.4102,
        "location_lon": 76.6950,
        "baseline_start": "2021-01-01",
        "monitoring_end": "2025-12-31"
    }
    response = client.post("/projects", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["project_id"] is not None
    assert data["project_name"] == "Nilgiri Hills Reforestation"
    assert data["project_type"] == "reforestation"
    assert data["status"] == "registered"

def test_create_project_invalid_type():
    payload = {
        "project_name": "Invalid Project Type Test",
        "project_type": "cookstoves",  # Out of MVP scope
        "location_lat": 12.0,
        "location_lon": 77.0,
        "baseline_start": "2021-01-01",
        "monitoring_end": "2025-12-31"
    }
    response = client.post("/projects", json=payload)
    assert response.status_code == 422  # Validation Error

def test_upload_documents_and_retrieve():
    # 1. Register project
    payload = {
        "project_name": "Western Ghats Afforestation",
        "project_type": "afforestation",
        "location_lat": 14.1234,
        "location_lon": 75.5678,
        "baseline_start": "2022-01-01",
        "monitoring_end": "2025-12-31"
    }
    res_proj = client.post("/projects", json=payload)
    assert res_proj.status_code == 201
    p_id = res_proj.json()["project_id"]

    # 2. Upload sample document
    file_content = b"Sample Project Proposal Content for Testing"
    files = [
        ("files", ("project_proposal.pdf", file_content, "application/pdf"))
    ]
    data = {"doc_type": "project_proposal"}

    res_doc = client.post(f"/projects/{p_id}/documents", files=files, data=data)
    assert res_doc.status_code == 201
    doc_data = res_doc.json()
    assert len(doc_data) == 1
    assert doc_data[0]["filename"] == "project_proposal.pdf"
    assert doc_data[0]["doc_type"] == "project_proposal"

    # 3. Get Project and verify documents array
    res_get = client.get(f"/projects/{p_id}")
    assert res_get.status_code == 200
    p_detail = res_get.json()
    assert len(p_detail["documents"]) == 1
    assert p_detail["documents"][0]["filename"] == "project_proposal.pdf"

    # 4. Verify Audit Trail entries in DB
    db = TestingSessionLocal()
    actions = db.query(AgentAction).filter_by(project_id=p_id).all()
    assert len(actions) >= 2
    action_types = [a.action_type for a in actions]
    assert "register_project" in action_types
    assert "upload_documents" in action_types
    db.close()
