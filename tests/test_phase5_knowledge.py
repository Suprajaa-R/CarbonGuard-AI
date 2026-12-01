import pytest
from backend.agents.knowledge_agent import KnowledgeAgent
from backend.constants.evidence_categories import CANONICAL_CATEGORIES

def test_knowledge_agent_checklist():
    agent = KnowledgeAgent()
    checklist = agent.get_checklist("afforestation")
    
    assert len(checklist) == 6
    categories = [item["category"] for item in checklist]
    
    for cat in categories:
        assert cat in CANONICAL_CATEGORIES

    # Verify total weights
    total_weight = sum(item["weight"] for item in checklist)
    assert total_weight == 26  # 5 + 4 + 5 + 5 + 3 + 4 = 26

def test_knowledge_agent_reforestation_fallback():
    agent = KnowledgeAgent()
    checklist = agent.get_checklist("reforestation")
    assert len(checklist) == 6
