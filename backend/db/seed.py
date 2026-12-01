from datetime import date, datetime
from backend.db.session import SessionLocal, engine, Base
from backend.db.models import (
    Project, ProjectDocument, EvidenceRecord, AgentAction, ValidationResult, Report, HumanFeedback
)
from backend.constants.evidence_categories import PROJECT_DOCUMENTATION, MONITORING_EVIDENCE

def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Check if sample project already exists
        existing = db.query(Project).filter_by(project_name="Western Ghats Afforestation Project").first()
        if existing:
            print("Seed project already exists.")
            return existing.project_id

        # 1. Project
        sample_project = Project(
            project_name="Western Ghats Afforestation Project",
            project_type="afforestation",
            location_lat=14.1234,
            location_lon=75.5678,
            baseline_start=date(2022, 1, 1),
            monitoring_end=date(2025, 12, 31),
            status="registered",
            replan_count=0
        )
        db.add(sample_project)
        db.flush()

        p_id = sample_project.project_id

        # 2. Document
        doc = ProjectDocument(
            project_id=p_id,
            filename="project_proposal.pdf",
            doc_type="project_proposal",
            storage_path=f"/storage/{p_id}/project_proposal.pdf"
        )
        db.add(doc)

        # 3. Evidence Record
        evidence = EvidenceRecord(
            project_id=p_id,
            category=PROJECT_PROPOSAL if 'PROJECT_PROPOSAL' in locals() else "project_documentation",
            source_agent="project_understanding",
            status="available",
            details={"title": "Proposal Document Overview"}
        )
        db.add(evidence)

        # 4. Agent Action
        action = AgentAction(
            project_id=p_id,
            agent_name="project_understanding",
            action_type="extract_profile",
            input_summary="project_proposal.pdf",
            output_summary="Extracted initial profile",
            reason="Initial project registration",
            status="success"
        )
        db.add(action)

        # 5. Validation Result
        validation = ValidationResult(
            project_id=p_id,
            evidence_score=50.0,
            missing_categories=["land_documentation", "monitoring_evidence"],
            inconsistency_flags=[]
        )
        db.add(validation)

        # 6. Report
        report = Report(
            project_id=p_id,
            content="# Initial MRV Assistance Draft Report\nProject registered."
        )
        db.add(report)

        # 7. Human Feedback
        feedback = HumanFeedback(
            project_id=p_id,
            reviewer="Lead Auditor",
            decision="request_evidence",
            comments="Please provide land ownership deed."
        )
        db.add(feedback)

        db.commit()
        print(f"Database seeded successfully. Created Project ID: {p_id}")
        return p_id
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
