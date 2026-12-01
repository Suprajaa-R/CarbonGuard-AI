import os
import yaml
from typing import List, Dict, Any
from backend.constants.evidence_categories import validate_category

class KnowledgeAgent:
    """
    Knowledge / Checklist Agent (Phase 5)
    Retrieves configurable evidence checklists for carbon project types.
    Strictly follows Guardrail G-3 (configurable data via YAML / ChromaDB).
    """

    def __init__(self, config_path: str = None):
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "knowledge", "checklist.yaml")
        
        self.config_path = config_path
        self.agent_name = "knowledge_agent"

    def get_checklist(self, project_type: str) -> List[Dict[str, Any]]:
        """Returns the weighted category checklist for the specified project_type."""
        p_type = (project_type or "afforestation").lower().strip()
        
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Checklist configuration file not found at {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        checklist = data.get(p_type, data.get("afforestation", []))
        
        # Validate canonical categories
        validated_checklist = []
        for item in checklist:
            cat = validate_category(item.get("category", ""))
            validated_checklist.append({
                "category": cat,
                "weight": item.get("weight", 1),
                "description": item.get("description", ""),
                "source_note": item.get("source_note", "")
            })

        return validated_checklist
