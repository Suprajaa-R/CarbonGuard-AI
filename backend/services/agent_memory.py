"""
Agent Memory System
Enables agents to learn from experience and recall past situations
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from backend.db.models import AgentAction


class AgentMemory:
    """
    Multi-level memory system for agentic AI:
    1. Short-term: Current conversation/task context
    2. Long-term: Learned patterns and rules
    3. Episodic: Past project experiences
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.short_term = []  # Current task context
        self.working_memory = {}  # Key-value cache
        self.pattern_db = {}  # Learned patterns
    
    # === SHORT-TERM MEMORY ===
    
    def add_to_short_term(self, item: Dict[str, Any]):
        """Add item to short-term memory (current task)"""
        self.short_term.append({
            **item,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Keep only recent items (last 20)
        if len(self.short_term) > 20:
            self.short_term = self.short_term[-20:]
    
    def get_short_term_context(self, last_n: int = 10) -> List[Dict]:
        """Get recent short-term memories"""
        return self.short_term[-last_n:]
    
    def clear_short_term(self):
        """Clear short-term memory (after task completion)"""
        self.short_term = []
    
    # === WORKING MEMORY ===
    
    def store(self, key: str, value: Any):
        """Store value in working memory"""
        self.working_memory[key] = value
    
    def retrieve(self, key: str, default: Any = None) -> Any:
        """Retrieve value from working memory"""
        return self.working_memory.get(key, default)
    
    def has(self, key: str) -> bool:
        """Check if key exists in working memory"""
        return key in self.working_memory
    
    # === EPISODIC MEMORY (Past Projects) ===
    
    def remember_project_outcome(
        self,
        project_id: int,
        situation: str,
        actions_taken: List[str],
        outcome: str,
        success: bool
    ):
        """Remember a project experience"""
        
        episode = AgentAction(
            project_id=project_id,
            agent_name="episodic_memory",
            action_type="learn_episode",
            input_summary=situation,
            output_summary=json.dumps({
                "actions": actions_taken,
                "outcome": outcome,
                "success": success
            }),
            reason="Learning from project experience",
            status="success" if success else "failed"
        )
        self.db.add(episode)
        self.db.commit()
    
    def recall_similar_projects(
        self,
        situation_keywords: List[str],
        limit: int = 5
    ) -> List[Dict]:
        """
        Find similar past projects based on situation
        """
        # Query past episodes
        episodes = self.db.query(AgentAction).filter(
            AgentAction.action_type == "learn_episode"
        ).order_by(AgentAction.created_at.desc()).limit(limit * 2).all()
        
        # Simple keyword matching (could use embeddings for better results)
        relevant = []
        for episode in episodes:
            situation = episode.input_summary.lower()
            
            # Check if keywords match
            matches = sum(1 for kw in situation_keywords if kw.lower() in situation)
            if matches > 0:
                try:
                    output = json.loads(episode.output_summary)
                    relevant.append({
                        "project_id": episode.project_id,
                        "situation": episode.input_summary,
                        "actions_taken": output.get("actions", []),
                        "outcome": output.get("outcome", ""),
                        "success": output.get("success", False),
                        "relevance_score": matches / len(situation_keywords)
                    })
                except:
                    pass
        
        # Sort by relevance
        relevant.sort(key=lambda x: x['relevance_score'], reverse=True)
        return relevant[:limit]
    
    # === PATTERN LEARNING ===
    
    def learn_pattern(
        self,
        situation_type: str,
        effective_action: str,
        success_rate: float
    ):
        """
        Learn: "When X situation, doing Y works well"
        """
        if situation_type not in self.pattern_db:
            self.pattern_db[situation_type] = []
        
        self.pattern_db[situation_type].append({
            "action": effective_action,
            "success_rate": success_rate,
            "learned_at": datetime.utcnow().isoformat()
        })
    
    def get_best_action_for_situation(
        self,
        situation_type: str
    ) -> Optional[str]:
        """
        Get the most effective action for a situation type
        """
        if situation_type not in self.pattern_db:
            return None
        
        patterns = self.pattern_db[situation_type]
        if not patterns:
            return None
        
        # Return action with highest success rate
        best = max(patterns, key=lambda p: p['success_rate'])
        return best['action']
    
    # === REFLECTION & ANALYSIS ===
    
    def analyze_action_history(
        self,
        project_id: int
    ) -> Dict[str, Any]:
        """
        Analyze all actions taken on a project
        """
        actions = self.db.query(AgentAction).filter(
            AgentAction.project_id == project_id
        ).all()
        
        analysis = {
            "total_actions": len(actions),
            "successful_actions": sum(1 for a in actions if a.status == "success"),
            "failed_actions": sum(1 for a in actions if a.status == "failed"),
            "agents_involved": list(set(a.agent_name for a in actions)),
            "action_types": list(set(a.action_type for a in actions)),
            "timeline": [
                {
                    "agent": a.agent_name,
                    "action": a.action_type,
                    "status": a.status,
                    "timestamp": a.created_at.isoformat()
                }
                for a in actions
            ]
        }
        
        return analysis
    
    def get_insights_for_agent(
        self,
        agent_name: str
    ) -> Dict[str, Any]:
        """
        Get performance insights for a specific agent
        """
        actions = self.db.query(AgentAction).filter(
            AgentAction.agent_name == agent_name
        ).all()
        
        if not actions:
            return {"message": "No actions found for this agent"}
        
        successful = [a for a in actions if a.status == "success"]
        failed = [a for a in actions if a.status == "failed"]
        
        return {
            "agent_name": agent_name,
            "total_actions": len(actions),
            "success_rate": len(successful) / len(actions) if actions else 0,
            "most_common_action": self._most_common([a.action_type for a in actions]),
            "average_response_time": "N/A",  # Would need timing data
            "improvement_suggestions": self._generate_suggestions(failed)
        }
    
    def _most_common(self, items: List[str]) -> str:
        """Get most common item in list"""
        if not items:
            return "None"
        return max(set(items), key=items.count)
    
    def _generate_suggestions(self, failed_actions: List) -> List[str]:
        """Generate improvement suggestions from failures"""
        suggestions = []
        
        if not failed_actions:
            return ["Continue current approach - no failures detected"]
        
        # Analyze failure patterns
        failure_types = [a.action_type for a in failed_actions]
        common_failure = self._most_common(failure_types)
        
        suggestions.append(f"Review '{common_failure}' action - it fails frequently")
        
        if len(failed_actions) > 5:
            suggestions.append("Consider adding more validation before actions")
        
        return suggestions
    
    # === MEMORY CONSOLIDATION ===
    
    def consolidate_learnings(self):
        """
        Analyze all past experiences and extract patterns
        This runs periodically to improve agent performance
        """
        all_episodes = self.db.query(AgentAction).filter(
            AgentAction.action_type == "learn_episode"
        ).all()
        
        # Group by situation types
        situation_groups = {}
        for episode in all_episodes:
            # Simple grouping by keywords
            situation = episode.input_summary.lower()
            
            key_phrases = ["missing evidence", "incomplete documents", "unclear boundaries"]
            for phrase in key_phrases:
                if phrase in situation:
                    if phrase not in situation_groups:
                        situation_groups[phrase] = []
                    
                    try:
                        output = json.loads(episode.output_summary)
                        situation_groups[phrase].append({
                            "actions": output.get("actions", []),
                            "success": output.get("success", False)
                        })
                    except:
                        pass
        
        # Learn patterns
        for situation_type, episodes in situation_groups.items():
            if not episodes:
                continue
            
            # Count action effectiveness
            action_success = {}
            for ep in episodes:
                for action in ep["actions"]:
                    if action not in action_success:
                        action_success[action] = {"success": 0, "total": 0}
                    
                    action_success[action]["total"] += 1
                    if ep["success"]:
                        action_success[action]["success"] += 1
            
            # Store best actions
            for action, stats in action_success.items():
                success_rate = stats["success"] / stats["total"] if stats["total"] > 0 else 0
                if success_rate > 0.5:  # Only learn effective patterns
                    self.learn_pattern(situation_type, action, success_rate)
        
        return {
            "patterns_learned": len(self.pattern_db),
            "situation_types": list(self.pattern_db.keys())
        }
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get statistics about memory usage"""
        return {
            "short_term_items": len(self.short_term),
            "working_memory_keys": len(self.working_memory),
            "learned_patterns": len(self.pattern_db),
            "episodic_memories": self.db.query(AgentAction).filter(
                AgentAction.action_type == "learn_episode"
            ).count()
        }
