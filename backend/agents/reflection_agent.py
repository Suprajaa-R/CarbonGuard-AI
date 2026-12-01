"""
Reflection Agent — Root Cause Analysis & Replan Generator
=========================================================
Analyzes contradiction reports, missing evidence, and agent outputs to:
  1. Determine root cause of failure/conflict
  2. Issue actionable replan instructions or evidence request recommendations
  3. Track replan count against MAX_REPLAN_CYCLES limit
"""

import json
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from backend.db.models import Project, AgentAction
from backend.config import settings
from backend.agents.contradiction_agent import ContradictionReport
from backend.schemas.agent_outputs import ProjectProfileOutput


@dataclass
class ReflectionResult:
    project_id: int
    root_cause: str
    replan_count: int
    max_replan_reached: bool
    recommended_action: str  # evidence request, review flag, ready for review, or human escalation
    missing_evidence_categories: List[str]
    audit_notes: str
    generated_at: str


class ReflectionAgent:
    """
    Phase 9 — Reflection Agent
    Diagnoses underlying causes for validation/contradiction issues and formulates
    recovery steps or escalates to human review.
    """

    AGENT_NAME = "reflection_agent"

    def run(
        self,
        project_id: int,
        db: Session,
        contradiction_report: Optional[ContradictionReport] = None,
        profile_output: Optional[ProjectProfileOutput] = None,
        mrv_score: Optional[float] = None,
        mrv_decision: Optional[str] = None,
    ) -> ReflectionResult:

        project = db.query(Project).filter(Project.project_id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")

        # Increment replan counter
        project.replan_count = (project.replan_count or 0) + 1
        current_replan = project.replan_count
        max_reached = current_replan >= settings.MAX_REPLAN_CYCLES

        missing_categories = profile_output.missing_evidence if profile_output else []

        root_causes = []
        action = "READY_FOR_REVIEW"

        # Priority 1: Missing Evidence → REQUEST_EVIDENCE
        if missing_categories:
            root_causes.append(f"Missing required evidence categories: {', '.join(missing_categories)}")
            action = "REQUEST_EVIDENCE" if not max_reached else "REJECT_HUMAN_REVIEW"

        if mrv_score is not None and mrv_score < 0.55:
            root_causes.append(
                f"MRV screening score is below the review threshold ({mrv_score:.3f}): {mrv_decision or 'low score'}"
            )
            if not missing_categories:
                action = "REJECT_HUMAN_REVIEW"
        elif (mrv_score is not None and mrv_score < 0.80) and not missing_categories:
            root_causes.append(
                f"MRV screening requires additional review ({mrv_score:.3f}): {mrv_decision or 'conditional score'}"
            )
            action = "FLAG_FOR_REVIEW"

        # Priority 2: Contradiction Reports (if missing evidence didn't already override)
        if contradiction_report and contradiction_report.has_conflicts:
            for conflict in contradiction_report.conflicts:
                ctype = conflict.get("type")
                if ctype == "DOCUMENT_INCONSISTENCY":
                    root_causes.append(f"Internal document inconsistency: {conflict.get('description')}")
                    if not missing_categories:
                        action = "REQUEST_EVIDENCE" if not max_reached else "REJECT_HUMAN_REVIEW"
                elif ctype == "VEGETATION_DECLINE_CANDIDATE":
                    root_causes.append("Coordinate-buffer NDVI decreased; check seasonality and project geometry with a human reviewer.")
                    if not missing_categories:
                        action = "FLAG_FOR_REVIEW"

        if max_reached and action not in ("READY_FOR_REVIEW", "REJECT_HUMAN_REVIEW"):
            root_causes.append(f"Maximum replan limit reached ({settings.MAX_REPLAN_CYCLES} cycles). Escalating to human reviewer.")
            action = "REJECT_HUMAN_REVIEW"

        final_root_cause = " | ".join(root_causes) if root_causes else "All evidence consistent and verified."

        # Update Project Status
        if action in ("READY_FOR_REVIEW", "FLAG_FOR_REVIEW"):
            project.status = "ready_for_review"
        else:
            project.status = "needs_evidence"

        # ── Audit Trail Logging ────────────────────────────────────────────
        db.add(AgentAction(
            project_id=project_id,
            agent_name=self.AGENT_NAME,
            action_type="reflection_diagnosis",
            input_summary=f"Replan Cycle: {current_replan}/{settings.MAX_REPLAN_CYCLES}, Conflicts: {contradiction_report.conflict_count if contradiction_report else 0}",
            output_summary=json.dumps({
                "root_cause": final_root_cause,
                "recommended_action": action,
                "replan_count": current_replan,
                "max_replan_reached": max_reached,
            }),
            reason="Root cause diagnosis and iterative replan recommendation",
            status="success",
        ))
        db.commit()

        return ReflectionResult(
            project_id=project_id,
            root_cause=final_root_cause,
            replan_count=current_replan,
            max_replan_reached=max_reached,
            recommended_action=action,
            missing_evidence_categories=missing_categories,
            audit_notes=f"Reflection completed on cycle {current_replan}. Action: {action}",
            generated_at=datetime.utcnow().isoformat(),
        )
