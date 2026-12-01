"""
LangGraph-based Agent Orchestration for CarbonGuard AI
Phase 9 Implementation: State Graph for multi-agent workflow
Works with LocalLLM (no Anthropic API required)
"""

from typing import TypedDict, List, Dict
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
from backend.config import settings
from backend.db.models import Project, AgentAction
from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
from backend.services.local_llm import get_local_llm


# Define the state structure for the agent workflow
class AgentState(TypedDict):
    project_id: int
    project_type: str
    available_evidence: List[str]
    missing_evidence: List[str]
    current_phase: str
    replan_count: int
    messages: List[str]
    next_action: str
    final_decision: str


class LangGraphOrchestrator:
    """
    Orchestrates multi-agent workflow using LangGraph state machines.
    Manages the complete MRV evidence collection pipeline.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.max_replans = settings.MAX_REPLAN_CYCLES

        # Use LocalLLM (Ollama / TinyLlama / rule-based — no API needed)
        self.llm = get_local_llm()

        # Initialize specialized agents
        self.understanding_agent = ProjectUnderstandingAgent()

        # Build the state graph
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph state machine for agent orchestration."""
        workflow = StateGraph(AgentState)
        
        # Add nodes (agent phases)
        workflow.add_node("understand_project", self.understand_project_node)
        workflow.add_node("assess_evidence", self.assess_evidence_node)
        workflow.add_node("plan_collection", self.plan_collection_node)
        workflow.add_node("collect_evidence", self.collect_evidence_node)
        workflow.add_node("validate_evidence", self.validate_evidence_node)
        workflow.add_node("generate_report", self.generate_report_node)
        workflow.add_node("replan", self.replan_node)
        workflow.add_node("escalate_human", self.escalate_human_node)
        
        # Define edges (workflow transitions)
        workflow.set_entry_point("understand_project")
        
        # Conditional routing based on state
        workflow.add_conditional_edges(
            "understand_project",
            self.route_after_understanding,
            {
                "assess_evidence": "assess_evidence",
                "escalate": "escalate_human"
            }
        )
        
        workflow.add_conditional_edges(
            "assess_evidence",
            self.route_after_assessment,
            {
                "plan_collection": "plan_collection",
                "validate": "validate_evidence",
                "escalate": "escalate_human"
            }
        )
        
        workflow.add_conditional_edges(
            "plan_collection",
            self.route_after_planning,
            {
                "collect": "collect_evidence",
                "replan": "replan",
                "escalate": "escalate_human"
            }
        )
        
        workflow.add_edge("collect_evidence", "validate_evidence")
        
        workflow.add_conditional_edges(
            "validate_evidence",
            self.route_after_validation,
            {
                "generate_report": "generate_report",
                "replan": "replan",
                "escalate": "escalate_human"
            }
        )
        
        workflow.add_conditional_edges(
            "replan",
            self.route_after_replan,
            {
                "assess_evidence": "assess_evidence",
                "escalate": "escalate_human"
            }
        )
        
        workflow.add_edge("generate_report", END)
        workflow.add_edge("escalate_human", END)
        
        return workflow.compile()
    
    # Node implementations
    def understand_project_node(self, state: AgentState) -> AgentState:
        """Phase 4: Project Understanding - Extract profile and evidence inventory."""
        profile = self.understanding_agent.run(state["project_id"], self.db)
        
        state["available_evidence"] = profile.available_evidence
        state["missing_evidence"] = profile.missing_evidence
        state["current_phase"] = "understanding_complete"
        state["messages"].append(f"Understanding: {profile.reasoning}")
        
        return state
    
    def assess_evidence_node(self, state: AgentState) -> AgentState:
        """Phase 5: Evidence Assessment - Evaluate completeness and gaps."""
        missing_count = len(state["missing_evidence"])
        available_count = len(state["available_evidence"])
        
        assessment = {
            "completeness_score": available_count / (available_count + missing_count) if (available_count + missing_count) > 0 else 0,
            "critical_gaps": state["missing_evidence"],
            "status": "complete" if missing_count == 0 else "incomplete"
        }
        
        state["current_phase"] = "assessment_complete"
        state["messages"].append(f"Assessment: {assessment['completeness_score']:.1%} complete, {missing_count} gaps")
        
        if assessment["status"] == "complete":
            state["next_action"] = "validate"
        else:
            state["next_action"] = "plan_collection"
        
        return state
    
    def plan_collection_node(self, state: AgentState) -> AgentState:
        """Phase 6: Adaptive Evidence Collection Planning — uses LocalLLM."""
        prompt = (
            f"Create an evidence collection plan.\n"
            f"Missing: {', '.join(state['missing_evidence'])}\n"
            f"Available: {', '.join(state['available_evidence'])}\n"
            f"Project type: {state['project_type']}\n"
            f"For each missing category, suggest data source and priority."
        )
        try:
            plan = self.llm.generate(prompt, max_tokens=300)
            state["current_phase"] = "planning_complete"
            state["messages"].append(f"Plan created for {len(state['missing_evidence'])} gaps")
            state["next_action"] = "collect"
            self._log_agent_action(
                state["project_id"], "evidence_planner",
                "create_collection_plan", plan[:500]
            )
        except Exception as e:
            state["messages"].append(f"Planning error: {str(e)}")
            state["next_action"] = "escalate"
        return state
    
    def collect_evidence_node(self, state: AgentState) -> AgentState:
        """Phase 7-8: Evidence Collection Execution (simulated for now)."""
        # In production, this would trigger satellite data fetch, API calls, etc.
        state["current_phase"] = "collection_simulated"
        state["messages"].append("Evidence collection triggered")
        return state
    
    def validate_evidence_node(self, state: AgentState) -> AgentState:
        """Validate collected evidence completeness and quality."""
        missing_count = len(state["missing_evidence"])
        
        if missing_count == 0:
            state["next_action"] = "generate_report"
            state["messages"].append("Validation passed: All evidence complete")
        elif state["replan_count"] >= self.max_replans:
            state["next_action"] = "escalate"
            state["messages"].append(f"Max replans ({self.max_replans}) reached")
        else:
            state["next_action"] = "replan"
            state["messages"].append("Validation: Gaps remain, replanning needed")
        
        return state
    
    def replan_node(self, state: AgentState) -> AgentState:
        """Replan evidence collection strategy."""
        state["replan_count"] += 1
        state["messages"].append(f"Replan cycle {state['replan_count']}/{self.max_replans}")
        
        if state["replan_count"] >= self.max_replans:
            state["next_action"] = "escalate"
        else:
            state["next_action"] = "assess_evidence"
        
        return state
    
    def generate_report_node(self, state: AgentState) -> AgentState:
        """Phase 10: Generate final MRV report."""
        state["current_phase"] = "report_generated"
        state["final_decision"] = "ready_for_review"
        state["messages"].append("Final report generated")
        
        return state
    
    def escalate_human_node(self, state: AgentState) -> AgentState:
        """Escalate to human review."""
        state["current_phase"] = "human_escalation"
        state["final_decision"] = "requires_human_review"
        state["messages"].append("Escalated to human verifier")
        
        # Update project status in database
        project = self.db.query(Project).filter(Project.project_id == state["project_id"]).first()
        if project:
            project.status = "needs_evidence"
            project.replan_count = state["replan_count"]
            self.db.commit()
        
        return state
    
    # Routing functions
    def route_after_understanding(self, state: AgentState) -> str:
        return "assess_evidence"
    
    def route_after_assessment(self, state: AgentState) -> str:
        return state["next_action"]
    
    def route_after_planning(self, state: AgentState) -> str:
        return state["next_action"]
    
    def route_after_validation(self, state: AgentState) -> str:
        return state["next_action"]
    
    def route_after_replan(self, state: AgentState) -> str:
        return state["next_action"]
    
    def _log_agent_action(self, project_id: int, agent_name: str, action_type: str, details: str):
        """Log agent action to audit trail."""
        action = AgentAction(
            project_id=project_id,
            agent_name=agent_name,
            action_type=action_type,
            output_summary=details[:500],
            reason="LangGraph orchestrated action",
            status="success"
        )
        self.db.add(action)
        self.db.commit()
    
    def run_workflow(self, project_id: int) -> Dict:
        """Execute the complete agent workflow for a project."""
        project = self.db.query(Project).filter(Project.project_id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        # Initialize state
        initial_state: AgentState = {
            "project_id": project_id,
            "project_type": project.project_type,
            "available_evidence": [],
            "missing_evidence": [],
            "current_phase": "initialized",
            "replan_count": 0,
            "messages": [],
            "next_action": "",
            "final_decision": ""
        }
        
        # Execute workflow
        final_state = self.workflow.invoke(initial_state)
        
        return {
            "project_id": project_id,
            "final_phase": final_state["current_phase"],
            "decision": final_state["final_decision"],
            "replan_count": final_state["replan_count"],
            "execution_log": final_state["messages"]
        }
