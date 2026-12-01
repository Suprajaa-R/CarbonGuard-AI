from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.db.session import Base

class Project(Base):
    __tablename__ = "projects"

    project_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_name = Column(String(255), nullable=False)
    project_type = Column(String(100), nullable=False)  # 'afforestation' or 'reforestation'
    location_lat = Column(Float, nullable=False)
    location_lon = Column(Float, nullable=False)
    baseline_start = Column(Date, nullable=False)
    monitoring_end = Column(Date, nullable=False)
    status = Column(String(50), default="registered")  # registered, analyzing, needs_evidence, ready_for_review, approved, rejected
    replan_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    documents = relationship("ProjectDocument", back_populates="project", cascade="all, delete-orphan")
    evidence = relationship("EvidenceRecord", back_populates="project", cascade="all, delete-orphan")
    actions = relationship("AgentAction", back_populates="project", cascade="all, delete-orphan")
    validations = relationship("ValidationResult", back_populates="project", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="project", cascade="all, delete-orphan")
    feedback = relationship("HumanFeedback", back_populates="project", cascade="all, delete-orphan")

class ProjectDocument(Base):
    __tablename__ = "project_documents"

    doc_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.project_id"), nullable=False)
    filename = Column(String(255), nullable=False)
    doc_type = Column(String(100), default="other")
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    storage_path = Column(String(500), nullable=False)

    project = relationship("Project", back_populates="documents")

class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    evidence_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.project_id"), nullable=False)
    category = Column(String(100), nullable=False)
    source_agent = Column(String(100), nullable=False)
    status = Column(String(50), default="available")
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="evidence")

class AgentAction(Base):
    __tablename__ = "agent_actions"

    action_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.project_id"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    action_type = Column(String(100), nullable=False)
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    reason = Column(Text, nullable=False)
    status = Column(String(50), default="success")
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="actions")

class ValidationResult(Base):
    __tablename__ = "validation_results"

    validation_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.project_id"), nullable=False)
    evidence_score = Column(Float, nullable=False)
    missing_categories = Column(JSON, nullable=True)
    inconsistency_flags = Column(JSON, nullable=True)
    run_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="validations")

class Report(Base):
    __tablename__ = "reports"

    report_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.project_id"), nullable=False)
    content = Column(Text, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="reports")

class HumanFeedback(Base):
    __tablename__ = "human_feedback"

    feedback_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.project_id"), nullable=False)
    reviewer = Column(String(100), nullable=False)
    decision = Column(String(50), nullable=False)  # approve, reject, request_evidence
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="feedback")
