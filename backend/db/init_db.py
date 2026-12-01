from backend.db.session import engine, Base
from backend.db.models import Project, ProjectDocument, EvidenceRecord, AgentAction, ValidationResult, Report, HumanFeedback

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()
    print("Database tables created successfully.")
