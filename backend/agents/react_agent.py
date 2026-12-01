"""
ReAct Agent: Reasoning + Acting Pattern
True agentic AI that thinks, acts, observes, and reflects autonomously
Uses local LLM (Ollama) - no external API required
"""

import json
import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session


class ReActAgent:
    """
    Autonomous agent using ReAct (Reasoning + Acting) pattern
    
    The agent:
    1. THINKS about what to do next
    2. ACTS by using tools
    3. OBSERVES the results
    4. REFLECTS on progress
    5. LEARNS from experience
    """
    
    def __init__(self, llm_client=None):
        self.llm = llm_client  # Can be Ollama, or fallback to rule-based
        self.max_iterations = 15
        self.tools = self._register_tools()
        self.memory = []  # Episode memory
    
    def _register_tools(self) -> Dict[str, Dict]:
        """Register all tools the agent can use"""
        return {
            "read_project_info": {
                "description": "Get basic project information (type, location, dates)",
                "parameters": ["project_id"],
                "returns": "Project metadata",
                "when_to_use": "Start of investigation or need project context"
            },
            "list_documents": {
                "description": "List all documents uploaded for a project",
                "parameters": ["project_id"],
                "returns": "List of document filenames and types",
                "when_to_use": "Need to see what evidence is available"
            },
            "read_document": {
                "description": "Extract and read text from a specific document",
                "parameters": ["doc_id"],
                "returns": "Document text content",
                "when_to_use": "Need to examine document contents"
            },
            "search_documents": {
                "description": "Semantic search across all project documents in ChromaDB",
                "parameters": ["project_id", "query"],
                "returns": "Relevant text excerpts with similarity scores",
                "when_to_use": "Looking for specific information across documents"
            },
            "calculate_carbon_impact": {
                "description": "Calculate carbon sequestration, credits and revenue using IPCC methodology",
                "parameters": ["project_id"],
                "returns": "Carbon credits, revenue, SDG scores, verification requirements",
                "when_to_use": "Need to assess carbon potential or validate claimed credits"
            },
            "run_mrv_verification": {
                "description": "Run 10-criteria scientific MRV verification (IPCC + CCN standards)",
                "parameters": ["project_id"],
                "returns": "Pass/fail per criteria, overall score, decision, recommendations",
                "when_to_use": "Comprehensive evidence validation before certification decision"
            },
            "query_ccn_knowledge": {
                "description": "Query Smithsonian CCN scientific database for baseline carbon data",
                "parameters": ["query"],
                "returns": "Real-world carbon stock measurements from peer-reviewed studies",
                "when_to_use": "Need scientific baseline data or species/habitat reference values"
            },
            "check_evidence_category": {
                "description": "Check if specific evidence category is present",
                "parameters": ["project_id", "category"],
                "returns": "Boolean and confidence",
                "when_to_use": "Verifying evidence completeness"
            },
            "request_human_input": {
                "description": "Ask human verifier for help or clarification",
                "parameters": ["question"],
                "returns": "Escalation logged",
                "when_to_use": "Uncertain or need expert judgment"
            },
            "recall_similar_project": {
                "description": "Find similar past projects for reference",
                "parameters": ["project_type", "situation"],
                "returns": "Similar project examples",
                "when_to_use": "Encountering new situation, want to learn from past"
            }
        }
    
    def think(self, goal: str, context: Dict, iteration: int) -> Dict:
        """
        REASONING PHASE: Agent thinks about what to do next
        """
        if not self.llm or not self.llm.is_available():
            # Fallback: rule-based reasoning
            return self._fallback_reasoning(goal, context, iteration)
        
        # Build prompt for LLM
        prompt = self._build_thinking_prompt(goal, context, iteration)
        
        try:
            # LLM generates thought
            response = self.llm.generate(prompt)
            thought = self._parse_thought(response)
            return thought
        except Exception as e:
            print(f"LLM thinking failed: {e}, using fallback")
            return self._fallback_reasoning(goal, context, iteration)
    
    def _build_thinking_prompt(self, goal: str, context: Dict, iteration: int) -> str:
        """Build prompt for LLM to think about next action"""
        
        observations = context.get('observations', [])
        actions_taken = context.get('actions_taken', [])
        
        prompt = f"""You are an autonomous AI agent verifying carbon offset projects.

GOAL: {goal}

ITERATION: {iteration}/{self.max_iterations}

WHAT YOU'VE DONE SO FAR:
{self._format_history(actions_taken, observations)}

AVAILABLE TOOLS:
{self._format_tools()}

THINK STEP BY STEP:
1. What have I learned from my observations?
2. Am I making progress toward the goal?
3. What information do I still need?
4. Which tool should I use next to get that information?
5. Is the goal achieved, or should I continue?

Respond ONLY with valid JSON:
{{
    "reasoning": "your detailed thought process",
    "goal_achieved": false,
    "next_action": "tool_name",
    "parameters": {{"param": "value"}},
    "expected_outcome": "what I expect to learn",
    "confidence": 0.8
}}

If goal is achieved, set goal_achieved to true and next_action to "finalize".
"""
        return prompt
    
    def _fallback_reasoning(self, goal: str, context: Dict, iteration: int) -> Dict:
        """Rule-based reasoning when LLM unavailable"""
        observations = context.get('observations', [])
        actions_taken = context.get('actions_taken', [])
        
        # Smart heuristics based on state
        if iteration == 0:
            return {
                "reasoning": "Starting investigation. First, I need to understand the project.",
                "goal_achieved": False,
                "next_action": "read_project_info",
                "parameters": {"project_id": context.get('project_id')},
                "expected_outcome": "Project metadata and context",
                "confidence": 1.0
            }
        
        if 'read_project_info' not in [a['action'] for a in actions_taken]:
            return {
                "reasoning": "Need project context before proceeding",
                "goal_achieved": False,
                "next_action": "read_project_info",
                "parameters": {"project_id": context.get('project_id')},
                "expected_outcome": "Project information",
                "confidence": 1.0
            }
        
        if 'list_documents' not in [a['action'] for a in actions_taken]:
            return {
                "reasoning": "Need to see what evidence documents are available",
                "goal_achieved": False,
                "next_action": "list_documents",
                "parameters": {"project_id": context.get('project_id')},
                "expected_outcome": "List of documents",
                "confidence": 1.0
            }

        if 'request_human_input' in [a['action'] for a in actions_taken]:
            return {
                "reasoning": "Available project checks are complete; the remaining evidence gap is documented for human review.",
                "goal_achieved": True,
                "next_action": "finalize",
                "parameters": {},
                "expected_outcome": "A human-reviewable verification summary",
                "confidence": 0.8,
            }

        if 'search_documents' in [a['action'] for a in actions_taken]:
            return {
                "reasoning": "Semantic search did not resolve the evidence gap. Escalating the missing evidence for human review.",
                "goal_achieved": False,
                "next_action": "request_human_input",
                "parameters": {
                    "project_id": context.get('project_id'),
                    "question": "ChromaDB retrieval is unavailable or found no supporting evidence. Please review the project documents and provide the missing evidence.",
                },
                "expected_outcome": "Human review request recorded",
                "confidence": 0.8,
            }
        
        # Check if we have enough evidence categories
        categories_found = context.get('categories_found', [])
        if len(categories_found) < 6:
            return {
                "reasoning": f"Only found {len(categories_found)}/6 evidence categories. Need to search for missing evidence.",
                "goal_achieved": False,
                "next_action": "search_documents",
                "parameters": {
                    "project_id": context.get('project_id'),
                    "query": "baseline evidence vegetation land cover"
                },
                "expected_outcome": "Find missing evidence",
                "confidence": 0.7
            }
        
        # Goal achieved
        return {
            "reasoning": f"Found {len(categories_found)}/6 evidence categories. Ready to generate report.",
            "goal_achieved": True,
            "next_action": "finalize",
            "parameters": {},
            "expected_outcome": "Complete verification report",
            "confidence": 0.9
        }
    
    def act(self, action: str, parameters: Dict, db: Session) -> Any:
        """
        ACTING PHASE: Execute the chosen tool
        """
        if action not in self.tools:
            return {"error": f"Unknown tool: {action}"}
        
        # Execute tool
        try:
            result = self._execute_tool(action, parameters, db)
            return result
        except Exception as e:
            return {"error": str(e)}
    
    def _execute_tool(self, action: str, parameters: Dict, db: Session) -> Any:
        """Execute specific tool"""
        
        if action == "read_project_info":
            from backend.db.models import Project
            project = db.query(Project).filter(
                Project.project_id == parameters['project_id']
            ).first()
            if not project:
                return {"error": "Project not found"}
            return {
                "project_id": project.project_id,
                "name": project.project_name,
                "type": project.project_type,
                "location": (project.location_lat, project.location_lon),
                "baseline_start": str(project.baseline_start),
                "monitoring_end": str(project.monitoring_end),
                "status": project.status
            }
        
        elif action == "list_documents":
            from backend.db.models import ProjectDocument
            docs = db.query(ProjectDocument).filter(
                ProjectDocument.project_id == parameters['project_id']
            ).all()
            return {
                "count": len(docs),
                "documents": [
                    {
                        "doc_id": d.doc_id,
                        "filename": d.filename,
                        "doc_type": d.doc_type
                    }
                    for d in docs
                ]
            }
        
        elif action == "read_document":
            from backend.db.models import ProjectDocument
            from backend.services.document_processor import DocumentProcessor
            doc = db.query(ProjectDocument).filter(
                ProjectDocument.doc_id == parameters.get('doc_id')
            ).first()
            if not doc:
                return {"error": "Document not found"}
            processor = DocumentProcessor()
            text = processor.extract_text(doc.storage_path)
            return {
                "doc_id": doc.doc_id,
                "filename": doc.filename,
                "doc_type": doc.doc_type,
                "text_preview": text[:500] if text else "No text extracted",
                "full_length": len(text)
            }

        elif action == "search_documents":
            from backend.services.document_processor import DocumentProcessor
            processor = DocumentProcessor()
            try:
                results = processor.query_project_documents(
                    project_id=parameters['project_id'],
                    query=parameters['query'],
                    n_results=3
                )
                return results
            except Exception as e:
                return {"documents": [], "message": f"Vector search error: {e}"}

        elif action == "calculate_carbon_impact":
            from backend.db.models import Project
            from backend.services.carbon_calculator import get_carbon_calculator
            project = db.query(Project).filter(
                Project.project_id == parameters['project_id']
            ).first()
            if not project:
                return {"error": "Project not found"}
            calc = get_carbon_calculator()
            # Derive duration from project dates
            try:
                duration = max(1, (project.monitoring_end - project.baseline_start).days // 365)
            except Exception:
                duration = 10
            result = calc.calculate(
                ecosystem_type=project.project_type,
                area_hectares=float(getattr(project, 'area_hectares', 100) or 100),
                duration_years=duration,
                lat=float(project.location_lat),
                lon=float(project.location_lon),
            )
            return result

        elif action == "run_mrv_verification":
            from backend.db.models import Project, ProjectDocument
            from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
            from backend.services.mrv_verification import get_mrv_engine
            project = db.query(Project).filter(
                Project.project_id == parameters['project_id']
            ).first()
            if not project:
                return {"error": "Project not found"}
            docs = db.query(ProjectDocument).filter(
                ProjectDocument.project_id == parameters['project_id']
            ).all()
            # Build available evidence via understanding agent
            agent = ProjectUnderstandingAgent()
            profile = agent.run(parameters['project_id'], db)
            project_data = {
                "project_id": project.project_id,
                "project_type": project.project_type,
                "location_lat": project.location_lat,
                "location_lon": project.location_lon,
                "baseline_start": str(project.baseline_start),
                "monitoring_end": str(project.monitoring_end),
                "project_name": project.project_name,
            }
            doc_list = [{"doc_type": d.doc_type, "filename": d.filename} for d in docs]
            engine = get_mrv_engine()
            report = engine.verify_project(
                project_data=project_data,
                available_evidence=profile.available_evidence,
                documents=doc_list,
            )
            from dataclasses import asdict
            return asdict(report)

        elif action == "query_ccn_knowledge":
            from backend.services.ccn_knowledge_loader import get_ccn_loader
            loader = get_ccn_loader()
            results = loader.query(parameters.get('query', ''), n=5)
            return {
                "query": parameters.get('query'),
                "scientific_data": results,
                "source": "Smithsonian CCN Data Library v1.7.0"
            }

        elif action == "check_evidence_category":
            from backend.db.models import ProjectDocument
            docs = db.query(ProjectDocument).filter(
                ProjectDocument.project_id == parameters.get('project_id')
            ).all()
            category = parameters.get('category', '')
            found = any(
                category.lower() in (d.doc_type or '').lower() or
                category.lower() in (d.filename or '').lower()
                for d in docs
            )
            return {
                "category": category,
                "present": found,
                "confidence": 0.85 if found else 0.2,
                "documents_checked": len(docs)
            }

        elif action == "request_human_input":
            from backend.db.models import AgentAction
            project_id = parameters.get("project_id")
            if project_id is None:
                return {"error": "Project ID is required to record a human review request"}
            question = parameters.get("question", "Human review requested")
            db.add(AgentAction(
                project_id=project_id,
                agent_name="react_agent",
                action_type="request_human_input",
                input_summary=question[:500],
                output_summary="Human review requested for unresolved evidence gaps",
                reason="Automated verification could not resolve all evidence requirements",
                status="pending",
            ))
            db.commit()
            return {"status": "human_review_requested", "question": question}

        elif action == "finalize":
            return {"status": "complete", "message": "Verification finished"}

        else:
            return {"error": f"Tool {action} not implemented yet"}
    
    def reflect(self, thought: Dict, observation: Any, goal: str) -> Dict:
        """
        REFLECTION PHASE: Agent reviews its progress
        """
        if not self.llm:
            return self._fallback_reflection(thought, observation, goal)
        
        # LLM-based reflection
        prompt = f"""You performed action: {thought['next_action']}
You expected: {thought['expected_outcome']}
You observed: {json.dumps(observation, indent=2)}

Reflect on this:
1. Did you learn what you expected?
2. Was this action useful?
3. Are you closer to the goal: "{goal}"?
4. What new insights do you have?
5. Should you adjust your strategy?

JSON response:
{{
    "learned_as_expected": true/false,
    "action_useful": true/false,
    "progress_made": true/false,
    "new_insight": "what you learned",
    "strategy_adjustment": "any changes to approach"
}}
"""
        try:
            response = self.llm.generate(prompt)
            return json.loads(response)
        except:
            return self._fallback_reflection(thought, observation, goal)
    
    def _fallback_reflection(self, thought: Dict, observation: Any, goal: str) -> Dict:
        """Simple reflection without LLM"""
        has_error = isinstance(observation, dict) and 'error' in observation
        
        return {
            "learned_as_expected": not has_error,
            "action_useful": not has_error,
            "progress_made": not has_error,
            "new_insight": f"Executed {thought['next_action']}" + 
                          ("successfully" if not has_error else " but encountered error"),
            "strategy_adjustment": "Continue as planned" if not has_error else "Try alternative approach"
        }
    
    def run(self, goal: str, project_id: int, db: Session) -> Dict:
        """
        Main ReAct loop: Think → Act → Observe → Reflect
        """
        context = {
            "goal": goal,
            "project_id": project_id,
            "observations": [],
            "actions_taken": [],
            "reflections": [],
            "categories_found": []
        }
        
        print(f"\nAgent started with goal: {goal}\n")
        
        for iteration in range(self.max_iterations):
            print(f"--- Iteration {iteration + 1}/{self.max_iterations} ---")
            
            # === THINK ===
            thought = self.think(goal, context, iteration)
            print(f"THINK: {thought['reasoning']}")
            
            # Check if done
            if thought.get('goal_achieved'):
                print("GOAL ACHIEVED!")
                return self._generate_report(context)
            
            # === ACT ===
            action = thought['next_action']
            params = thought['parameters']
            print(f"ACT: {action}({params})")
            
            observation = self.act(action, params, db)
            context['observations'].append(observation)
            context['actions_taken'].append({
                "action": action,
                "params": params,
                "iteration": iteration
            })
            
            print(f"OBSERVE: {str(observation)[:200]}...")
            
            # === REFLECT ===
            reflection = self.reflect(thought, observation, goal)
            context['reflections'].append(reflection)
            print(f"REFLECT: {reflection['new_insight']}\n")
            
            # === LEARN ===
            self.memory.append({
                "situation": thought['reasoning'],
                "action": action,
                "outcome": observation,
                "useful": reflection['action_useful']
            })
        
        # Max iterations reached
        print("Max iterations reached, escalating to human")
        return self._escalate_to_human(context)
    
    def _generate_report(self, context: Dict) -> Dict:
        """Generate final verification report"""
        return {
            "status": "complete",
            "goal": context['goal'],
            "iterations": len(context['actions_taken']),
            "actions_taken": len(context['actions_taken']),
            "observations": len(context['observations']),
            "decision": "ready_for_human_review",
            "reasoning_trace": [
                {
                    "action": a['action'],
                    "reflection": r['new_insight']
                }
                for a, r in zip(context['actions_taken'], context['reflections'])
            ]
        }
    
    def _escalate_to_human(self, context: Dict) -> Dict:
        """Escalate when agent can't complete task"""
        return {
            "status": "escalated",
            "reason": "Unable to complete goal within iteration limit",
            "context": context,
            "requires_human": True
        }
    
    def _format_history(self, actions: List, observations: List) -> str:
        """Format action history for prompt"""
        if not actions:
            return "Nothing yet - this is the first step."
        
        history = []
        for i, (action, obs) in enumerate(zip(actions, observations)):
            history.append(f"{i+1}. Action: {action['action']} → Observed: {str(obs)[:100]}")
        return "\n".join(history)
    
    def _format_tools(self) -> str:
        """Format tool descriptions for prompt"""
        formatted = []
        for name, info in self.tools.items():
            formatted.append(f"- {name}: {info['description']}")
            formatted.append(f"  When to use: {info['when_to_use']}")
        return "\n".join(formatted)
    
    def _parse_thought(self, response: str) -> Dict:
        """Parse LLM response into structured thought"""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        # Fallback
        return {
            "reasoning": "Unable to parse LLM response",
            "goal_achieved": False,
            "next_action": "request_human_input",
            "parameters": {"question": "Need help understanding situation"},
            "expected_outcome": "Human guidance",
            "confidence": 0.0
        }
