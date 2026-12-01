import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.db.models import AgentAction
from tests.conftest import TestingSessionLocal

client = TestClient(app)

def test_project_understanding_agent():
    # 1. Register project
    payload = {
        "project_name": "Cauvery Reforestation Drive",
        "project_type": "reforestation",
        "location_lat": 12.5,
        "location_lon": 76.8,
        "baseline_start": "2021-01-01",
        "monitoring_end": "2025-12-31"
    }
    res = client.post("/projects", json=payload)
    assert res.status_code == 201
    p_id = res.json()["project_id"]

    # 2. Upload proposal and monitoring report
    file_content = b"Proposal and monitoring text"
    client.post(
        f"/projects/{p_id}/documents",
        files=[("files", ("proposal.pdf", file_content, "application/pdf"))],
        data={"doc_type": "project_proposal"}
    )
    client.post(
        f"/projects/{p_id}/documents",
        files=[("files", ("monitoring_2024.pdf", file_content, "application/pdf"))],
        data={"doc_type": "monitoring_report"}
    )

    # 3. Call understand endpoint
    res_und = client.post(f"/projects/{p_id}/understand")
    assert res_und.status_code == 200
    profile = res_und.json()

    assert profile["project_type"] == "reforestation"
    assert "project_documentation" in profile["available_evidence"]
    assert "monitoring_evidence" in profile["available_evidence"]
    assert "land_documentation" in profile["missing_evidence"]

    # 4. Check project status updated to analyzing
    res_get = client.get(f"/projects/{p_id}")
    assert res_get.json()["status"] == "analyzing"

    # 5. Check audit trail
    db = TestingSessionLocal()
    actions = db.query(AgentAction).filter_by(project_id=p_id, agent_name="project_understanding_agent").all()
    assert len(actions) == 1
    assert actions[0].action_type == "extract_profile"
    assert "understanding" in actions[0].reason
    db.close()
