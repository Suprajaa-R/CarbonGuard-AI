import os
import re
from dataclasses import asdict
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from backend.db.session import get_db
from backend.db.models import Project, ProjectDocument, AgentAction, HumanFeedback
from backend.schemas.project import (
    ProjectCreate, ProjectResponse, ProjectDocumentResponse, ProjectQuestionRequest,
)
from backend.schemas.agent_outputs import ProjectProfileOutput

router = APIRouter(prefix="/projects", tags=["Projects"])

STORAGE_DIR = os.path.abspath("storage")


def _resolve_area(project_id: int, db) -> Optional[float]:
    """
    Scan uploaded documents for a claimed area (ha).
    Returns None when no documented area is available. A registered point
    coordinate is not a substitute for project-area evidence.
    """
    area_re = re.compile(r'(\d+(?:\.\d+)?)\s*(?:ha|hectares?)', re.IGNORECASE)
    docs = db.query(ProjectDocument).filter(ProjectDocument.project_id == project_id).all()
    best = None
    for doc in docs:
        try:
            from backend.services.document_processor import DocumentProcessor
            text = DocumentProcessor().extract_text(doc.storage_path or "")
            for m in area_re.finditer(text):
                val = float(m.group(1))
                if val > 0.5:
                    best = val if best is None else max(best, val)
        except Exception:
            pass
    if best:
        return best
    return best

@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(project_in: ProjectCreate, db: Session = Depends(get_db)):
    """Registers a new project and immediately advances it to the analysis phase."""
    new_project = Project(
        project_name=project_in.project_name,
        project_type=project_in.project_type,
        location_lat=project_in.location_lat,
        location_lon=project_in.location_lon,
        baseline_start=project_in.baseline_start,
        monitoring_end=project_in.monitoring_end,
        status="analyzing",   # skip "registered" — move straight to analysis
        replan_count=0
    )
    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    # ── Audit: registration ───────────────────────────────────────────────────
    db.add(AgentAction(
        project_id=new_project.project_id,
        agent_name="system",
        action_type="register_project",
        input_summary=f"Name: {new_project.project_name}, Type: {new_project.project_type}",
        output_summary=f"Project ID {new_project.project_id} registered — pipeline starting",
        reason="Initial human registration",
        status="success"
    ))
    db.commit()

    # ── Immediately run the understanding agent to determine next phase ───────
    try:
        from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
        profile = ProjectUnderstandingAgent().run(new_project.project_id, db)

        # Decide next status based on missing evidence
        if profile.missing_evidence:
            new_project.status = "needs_evidence"
            next_status_reason = (
                f"Missing evidence categories: {', '.join(profile.missing_evidence)}"
            )
        else:
            new_project.status = "ready_for_review"
            next_status_reason = "All required evidence categories present"

        db.add(AgentAction(
            project_id=new_project.project_id,
            agent_name="project_understanding_agent",
            action_type="initial_analysis",
            input_summary=f"Project type: {new_project.project_type}",
            output_summary=(
                f"Found: {profile.available_evidence} | "
                f"Missing: {profile.missing_evidence}"
            ),
            reason=next_status_reason,
            status="success"
        ))
        db.commit()
        db.refresh(new_project)

    except Exception as e:
        # Analysis failed — still better than staying "registered"; mark for review
        new_project.status = "needs_evidence"
        db.add(AgentAction(
            project_id=new_project.project_id,
            agent_name="system",
            action_type="initial_analysis",
            input_summary="Auto-analysis on registration",
            output_summary=f"Analysis error: {str(e)}",
            reason="Auto-analysis failed; flagged for manual evidence review",
            status="failed"
        ))
        db.commit()
        db.refresh(new_project)

    return new_project

@router.get("", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    """Lists all registered projects."""
    projects = db.query(Project).all()
    return projects

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Retrieves a single project with its document list."""
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return project

@router.post("/{project_id}/documents", response_model=List[ProjectDocumentResponse], status_code=status.HTTP_201_CREATED)
def upload_project_documents(
    project_id: int,
    files: List[UploadFile] = File(...),
    doc_type: str = Form("other"),
    db: Session = Depends(get_db)
):
    """Uploads supporting PDF/DOCX files for a project. Skips duplicate filenames."""
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    project_storage = os.path.join(STORAGE_DIR, str(project_id))
    os.makedirs(project_storage, exist_ok=True)

    # Get existing filenames to prevent duplicates
    existing_filenames = {
        d.filename for d in
        db.query(ProjectDocument).filter(ProjectDocument.project_id == project_id).all()
    }

    saved_docs = []
    skipped = []
    for file in files:
        if not file.filename:
            continue

        # Skip duplicate filenames
        if file.filename in existing_filenames:
            skipped.append(file.filename)
            continue

        # Save file to disk
        file_path = os.path.join(project_storage, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        doc = ProjectDocument(
            project_id=project_id,
            filename=file.filename,
            doc_type=doc_type,
            storage_path=file_path
        )
        db.add(doc)
        saved_docs.append(doc)
        existing_filenames.add(file.filename)

    db.commit()
    for doc in saved_docs:
        db.refresh(doc)

    if saved_docs:
        filenames_str = ", ".join([d.filename for d in saved_docs])
        db.add(AgentAction(
            project_id=project_id,
            agent_name="system",
            action_type="upload_documents",
            input_summary=f"Files: {filenames_str}",
            output_summary=f"Saved {len(saved_docs)} files to storage/{project_id}/. Skipped duplicates: {skipped}",
            reason="Human supporting document submission",
            status="success"
        ))
        db.commit()

    return saved_docs

@router.post("/{project_id}/understand", response_model=ProjectProfileOutput)
def understand_project_endpoint(project_id: int, db: Session = Depends(get_db)):
    """Triggers Project Understanding Agent to construct project profile and evidence inventory."""
    from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
    agent = ProjectUnderstandingAgent()
    try:
        profile = agent.run(project_id, db)
        return profile
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{project_id}/ask")
def ask_project_endpoint(
    project_id: int, request: ProjectQuestionRequest, db: Session = Depends(get_db)
):
    """Answer a question using project-scoped ChromaDB retrieval and the local LLM."""
    from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
    try:
        return ProjectUnderstandingAgent().answer_project_question(
            project_id=project_id,
            question=request.question,
            db=db,
            include_ccn=request.include_ccn,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{project_id}/orchestrate")
def orchestrate_workflow_endpoint(project_id: int, db: Session = Depends(get_db)):
    """
    Triggers LangGraph-based agent orchestration workflow (Phase 9).
    Executes the complete MRV evidence collection and validation pipeline.
    """
    from backend.agents.langgraph_orchestrator import LangGraphOrchestrator
    
    try:
        orchestrator = LangGraphOrchestrator(db)
        result = orchestrator.run_workflow(project_id)
        return {
            "status": "success",
            "project_id": project_id,
            "workflow_result": result
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow execution error: {str(e)}")

@router.post("/{project_id}/verify-agentic")
def verify_project_agentic(project_id: int, db: Session = Depends(get_db)):
    """
    TRUE AGENTIC AI VERIFICATION
    Uses ReAct agent that autonomously reasons about what to do
    """
    from backend.agents.react_agent import ReActAgent
    from backend.services.local_llm import get_local_llm
    
    try:
        # Create autonomous agent
        llm = get_local_llm()
        agent = ReActAgent(llm_client=llm)
        
        # Agent autonomously figures out how to verify
        goal = f"Verify that carbon project {project_id} has complete and valid evidence for certification"
        
        result = agent.run(goal=goal, project_id=project_id, db=db)
        
        return {
            "status": "success",
            "agent_type": "ReAct (Reasoning + Acting)",
            "llm_backend": llm.get_backend_info(),
            "result": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution error: {str(e)}")

@router.post("/{project_id}/verify-multi-agent")
def verify_project_multi_agent(project_id: int, db: Session = Depends(get_db)):
    """
    MULTI-AGENT SYSTEM VERIFICATION
    Multiple specialized agents collaborate to verify the project
    """
    from backend.agents.multi_agent_system import CoordinatorAgent
    
    try:
        coordinator = CoordinatorAgent(db)
        result = coordinator.coordinate_project_verification(project_id)
        
        return {
            "status": "success",
            "system_type": "Multi-Agent Collaborative System",
            "agents_used": result.get("agents_involved", []),
            "result": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multi-agent error: {str(e)}")

@router.get("/{project_id}/agent-status")
def get_agent_status(project_id: int, db: Session = Depends(get_db)):
    """Get status of all agents and memory for a project"""
    from backend.agents.multi_agent_system import CoordinatorAgent
    from backend.services.agent_memory import AgentMemory
    try:
        coordinator = CoordinatorAgent(db)
        memory = AgentMemory(db)
        return {
            "project_id": project_id,
            "agent_system": coordinator.get_agent_status(),
            "memory": memory.get_memory_stats(),
            "action_history": memory.analyze_action_history(project_id)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{project_id}/calculate-carbon")
def calculate_carbon_endpoint(project_id: int, db: Session = Depends(get_db)):
    """
    Calculate carbon impact using IPCC + CCN methodology.
    Returns sequestration, credits, revenue, SDG scores, verification requirements.
    """
    from backend.db.models import Project
    from backend.services.carbon_calculator import get_carbon_calculator
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    try:
        calc = get_carbon_calculator()
        try:
            duration = max(1, (project.monitoring_end - project.baseline_start).days // 365)
        except Exception:
            duration = 10
        area_ha = float(getattr(project, 'area_hectares', 0) or 0) or _resolve_area(project_id, db)
        if area_ha is None or area_ha <= 0:
            raise HTTPException(
                status_code=422,
                detail="No project area claim is available. Provide a claimed area or upload a document that states it.",
            )
        result = calc.calculate(
            ecosystem_type=project.project_type,
            area_hectares=area_ha,
            duration_years=duration,
            lat=float(project.location_lat),
            lon=float(project.location_lon),
        )
        return {"status": "success", "project_id": project_id, "carbon_impact": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{project_id}/mrv-verify")
def mrv_verify_endpoint(project_id: int, db: Session = Depends(get_db)):
    """
    Run 10-criteria scientific MRV verification (IPCC + CCN standards).
    Replaces simple evidence checklist with proper verification criteria.
    """
    from backend.db.models import Project, ProjectDocument
    from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
    from backend.services.mrv_verification import get_mrv_engine
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    try:
        docs = db.query(ProjectDocument).filter(
            ProjectDocument.project_id == project_id
        ).all()
        ua = ProjectUnderstandingAgent()
        profile = ua.run(project_id, db)
        project_data = {
            "project_id": project.project_id,
            "project_name": project.project_name,
            "project_type": project.project_type,
            "location_lat": project.location_lat,
            "location_lon": project.location_lon,
            "baseline_start": str(project.baseline_start),
            "monitoring_end": str(project.monitoring_end),
        }
        doc_list = [{"doc_type": d.doc_type, "filename": d.filename} for d in docs]
        engine = get_mrv_engine()
        report = engine.verify_project(
            project_data=project_data,
            available_evidence=profile.available_evidence,
            documents=doc_list,
        )
        return {"status": "success", "project_id": project_id, "mrv_report": asdict(report)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{project_id}/analyze-documents")
def analyze_documents_endpoint(project_id: int, db: Session = Depends(get_db)):
    """
    Document Intelligence Agent — extracts dates, coordinates, activities
    and applies 3 inconsistency rules (date overlap, coord delta, activity gap).
    """
    from backend.agents.document_intelligence_agent import DocumentIntelligenceAgent
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    try:
        agent = DocumentIntelligenceAgent()
        results = agent.run(project_id, db)
        return {
            "status": "success",
            "project_id": project_id,
            "documents_analyzed": len(results),
            "results": [r.model_dump() for r in results]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{project_id}/knowledge-checklist")
def get_knowledge_checklist(project_id: int, db: Session = Depends(get_db)):
    """
    Knowledge Agent — returns the evidence checklist for this project type.
    """
    from backend.agents.knowledge_agent import KnowledgeAgent
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    try:
        agent = KnowledgeAgent()
        checklist = agent.get_checklist(project.project_type)
        return {
            "status": "success",
            "project_id": project_id,
            "project_type": project.project_type,
            "checklist": checklist
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/admin/load-ccn-knowledge")
def load_ccn_knowledge(max_rows: Optional[int] = None):
    """
    Load Smithsonian CCN Data Library into ChromaDB knowledge base.
    max_rows: optional row cap per table for development; omit to load all records.
    Idempotent — skips if already loaded.
    """
    from backend.services.ccn_knowledge_loader import get_ccn_loader
    try:
        loader = get_ccn_loader()
        stats = loader.load_all(max_rows=max_rows)
        return {"status": "success", "stats": stats}
    except Exception as e:
        if "ChromaDB is not installed" in str(e):
            raise HTTPException(
                status_code=503,
                detail="CCN semantic indexing is unavailable because ChromaDB is not installed in this environment.",
            )
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/admin/ccn-query")
def query_ccn_knowledge(q: str = "mangrove carbon stock tropical"):
    """Query the CCN scientific knowledge base directly."""
    from backend.services.ccn_knowledge_loader import get_ccn_loader
    try:
        loader = get_ccn_loader()
        results = loader.query(q, n=5)
        return {
            "query": q,
            "results": results,
            "source": "Smithsonian CCN Data Library v1.7.0"
        }
    except Exception as e:
        if "ChromaDB is not installed" in str(e):
            raise HTTPException(
                status_code=503,
                detail="CCN semantic search is unavailable because ChromaDB is not installed in this environment.",
            )
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/{project_id}/full-verification")
def full_verification_pipeline(
    project_id: int,
    claimed_area_ha: float = 0.0,   # 0 = extract from project documents
    db: Session = Depends(get_db),
):
    """
    FULL AGENTIC PIPELINE:
      Document Agent → Geo Agent → Satellite Agent → Carbon Agent
           → Contradiction Agent → Reflection Agent → Decision

    claimed_area_ha: 0 = extract from uploaded documents; otherwise pass it explicitly.
    Satellite values come only from Copernicus Data Space or are returned as unavailable.
    """
    from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
    from backend.agents.geo_agent                    import GeoAgent
    from backend.agents.satellite_agent              import SatelliteAgent
    from backend.agents.document_intelligence_agent  import DocumentIntelligenceAgent
    from backend.agents.contradiction_agent          import ContradictionAgent
    from backend.agents.reflection_agent             import ReflectionAgent
    from backend.services.mrv_verification           import get_mrv_engine
    from backend.services.carbon_calculator          import get_carbon_calculator
    from dataclasses import asdict

    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    try:
        # ── Step 1: Document Understanding ───────────────────────────────────
        profile = ProjectUnderstandingAgent().run(project_id, db)
        docs = db.query(ProjectDocument).filter(
            ProjectDocument.project_id == project_id
        ).all()
        doc_list = [{"doc_type": d.doc_type, "filename": d.filename} for d in docs]

        # ── Step 2: MRV Score ─────────────────────────────────────────────────
        project_data = {
            "project_id":    project.project_id,
            "project_name":  project.project_name,
            "project_type":  project.project_type,
            "location_lat":  project.location_lat,
            "location_lon":  project.location_lon,
            "baseline_start": str(project.baseline_start),
            "monitoring_end": str(project.monitoring_end),
        }
        mrv_report = get_mrv_engine().verify_project(
            project_data, profile.available_evidence, doc_list
        )

        # ── Step 3: Geo Agent (extracts claims and finds CCN context) ─────────
        geo_result = GeoAgent().run(project_id, db)

        # Resolve only from a caller-provided or document-claimed area. CCN
        # sample points and project-center buffers are not area measurements.
        area_basis = "caller_claim" if claimed_area_ha > 0 else "document_claim"
        if claimed_area_ha <= 0:
            claimed_area_ha = geo_result.claimed_area_ha or 0.0
        if claimed_area_ha <= 0:
            area_basis = "unavailable"

        # ── Step 4: Document Intelligence (date / coord / activity checks) ────
        doc_intel_results = DocumentIntelligenceAgent().run(project_id, db)

        # ── Step 5: Satellite Agent ───────────────────────────────────────────
        sat_result = SatelliteAgent().run(
            project_id, db,
            claimed_area_ha=claimed_area_ha or 0.0,
        )

        # ── Step 6: Carbon estimate (only when claimed area is available) ─────
        carbon = None
        if claimed_area_ha > 0:
            try:
                duration = max(1, (project.monitoring_end - project.baseline_start).days // 365)
            except Exception:
                duration = 10
            carbon = get_carbon_calculator().calculate(
                ecosystem_type=project.project_type,
                area_hectares=claimed_area_ha,
                duration_years=duration,
                lat=float(project.location_lat),
                lon=float(project.location_lon),
            )

        # ── Step 7: Contradiction Agent ───────────────────────────────────────
        contra = ContradictionAgent().run(
            project_id, db,
            doc_outputs=doc_intel_results,
            satellite_res=sat_result,
        )

        # ── Step 8: Reflection Agent ──────────────────────────────────────────
        reflect = ReflectionAgent().run(
            project_id,
            db,
            contradiction_report=contra,
            profile_output=profile,
            mrv_score=mrv_report.overall_score,
            mrv_decision=mrv_report.decision,
        )

        # A pipeline recommendation is not a certification decision. Keep final
        # approval/rejection behind the explicit human-review endpoint.
        new_status = (
            "needs_evidence"
            if reflect.recommended_action == "REQUEST_EVIDENCE"
            else "ready_for_review"
        )
        project.status = new_status
        critical_count = sum(
            1 for item in contra.conflicts if item.get("severity") == "CRITICAL"
        )
        warning_count = sum(
            1 for item in contra.conflicts if item.get("severity") != "CRITICAL"
        )
        final_decision = (
            "REQUEST_EVIDENCE"
            if reflect.recommended_action == "REQUEST_EVIDENCE"
            else "FLAG_FOR_REVIEW"
            if reflect.recommended_action in ("FLAG_FOR_REVIEW", "REJECT_HUMAN_REVIEW")
            else "READY_FOR_REVIEW"
        )
        db.add(AgentAction(
            project_id=project_id,
            agent_name="reflection_agent",
            action_type="pipeline_decision",
            input_summary=f"MRV score: {mrv_report.overall_score:.2f}, conflicts: {contra.conflict_count}",
            output_summary=f"Recommendation: {final_decision} → status set to '{new_status}'",
            reason=reflect.root_cause[:500] if reflect.root_cause else "Pipeline complete",
            status="success"
        ))
        db.commit()

        return {
            "status":       "success",
            "project_id":   project_id,
            "pipeline_steps": {
                "1_document_understanding": {
                    "available_evidence": profile.available_evidence,
                    "missing_evidence":   profile.missing_evidence,
                },
                "2_mrv_score": {
                    "score":    mrv_report.overall_score,
                    "decision": mrv_report.decision,
                },
                "3_geo_agent": {
                    "claimed_ha":  geo_result.claimed_area_ha,
                    "measured_ha": geo_result.measured_area_ha,
                    "delta_pct":   geo_result.area_delta_pct,
                    "method":      geo_result.method,
                },
                "4_satellite_agent": {
                    "ndvi_change":   sat_result.ndvi_change,
                    "detected_ha":   sat_result.detected_change_ha,
                    "health":        sat_result.vegetation_health,
                    "data_source":   sat_result.data_source,
                    "flags":         sat_result.flags,
                    "availability_reason": sat_result.availability_reason,
                    "observation_metadata": sat_result.observation_metadata,
                },
                "5_carbon_agent": {
                    "annual_sequestration": carbon["annual_sequestration"] if carbon else None,
                    "credits": carbon["carbon_credits"] if carbon else None,
                    "revenue_usd": carbon["estimated_revenue_usd"] if carbon else None,
                    "area_basis": area_basis,
                },
                "6_contradiction_agent": {
                    "conflicts_found": contra.conflict_count,
                    "consistency_score": contra.consistency_score,
                    "critical": critical_count,
                    "warnings": warning_count,
                    "conflicts": [
                        {**item, "conflict_type": item.get("type", "UNKNOWN")}
                        for item in contra.conflicts
                    ],
                },
                "7_reflection_agent": {
                    "decision": reflect.recommended_action,
                    "reasoning": reflect.root_cause,
                    "evidence_requests": reflect.missing_evidence_categories,
                    "max_replan_reached": reflect.max_replan_reached,
                },
            },
            "final_decision":    final_decision,
            "project_status":    new_status,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")


# ── Human Review Endpoint ──────────────────────────────────────────────────────
from pydantic import BaseModel
from typing import Optional as _Opt

class ReviewRequest(BaseModel):
    decision: str          # approve | reject | request_evidence
    reviewer: str = "human"
    comments: _Opt[str] = ""

@router.post("/{project_id}/review")
def human_review(project_id: int, body: ReviewRequest, db: Session = Depends(get_db)):
    """
    Human reviewer approves, rejects, or requests more evidence for a project.
    Updates project status and writes to human_feedback audit table.
    """
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    decision = body.decision.lower().strip()
    if decision not in ("approve", "reject", "request_evidence"):
        raise HTTPException(
            status_code=422,
            detail="decision must be one of: approve, reject, request_evidence"
        )

    # Map decision → project status
    status_map = {
        "approve":           "approved",
        "reject":            "rejected",
        "request_evidence":  "needs_evidence",
    }
    new_status = status_map[decision]
    project.status = new_status

    # Persist human feedback record
    feedback = HumanFeedback(
        project_id=project_id,
        reviewer=body.reviewer or "human",
        decision=decision,
        comments=body.comments or "",
    )
    db.add(feedback)

    # Audit log
    db.add(AgentAction(
        project_id=project_id,
        agent_name="human_reviewer",
        action_type="human_review_decision",
        input_summary=f"Decision: {decision}, Reviewer: {body.reviewer}",
        output_summary=f"Project status set to '{new_status}'",
        reason=body.comments or f"Human reviewer: {decision}",
        status="success",
    ))
    db.commit()
    db.refresh(project)

    return {
        "status": "success",
        "project_id": project_id,
        "decision": decision,
        "new_project_status": new_status,
    }
