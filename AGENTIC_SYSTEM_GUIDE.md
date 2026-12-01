# TRUE Agentic AI System - User Guide

## 🎯 What You Now Have

A **REAL** agentic AI system that:
- ✅ **Thinks** autonomously about what to do next
- ✅ **Acts** by choosing and using tools
- ✅ **Observes** results of its actions
- ✅ **Reflects** on progress and adjusts strategy
- ✅ **Learns** from past experiences
- ✅ **Collaborates** through multi-agent teamwork
- ✅ **Works offline** - NO external API required!

---

## 🆚 Key Differences

### ❌ What We Had Before (Not Agentic)
```python
# Fixed workflow
1. Always read documents
2. Always classify with rules
3. Always check completeness
4. Return result
```

### ✅ What We Have Now (TRUE Agentic AI)
```python
# Agent reasons about each step
1. Agent thinks: "What do I need to know first?"
2. Agent acts: Uses read_project_info tool
3. Agent observes: Got project data
4. Agent reflects: "Good! Now I should check documents"
5. Agent thinks: "Which documents are most important?"
6. Agent acts: Uses search_documents for specific evidence
7. Agent observes: Found baseline data in appendix
8. Agent reflects: "Unexpected location but useful!"
9. ...continues autonomously until goal achieved
```

---

## 🚀 Quick Start

### Option 1: Install Ollama (Recommended for Best Results)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Download a model
ollama pull llama3.1:8b

# Verify it's running
ollama list
```

### Option 2: Use Without LLM (Still Agentic!)

The system uses intelligent rule-based reasoning when no LLM is available. It's still agentic because it:
- Makes decisions based on observations
- Chooses tools dynamically
- Adapts to different situations
- Learns from experience

---

## 🎮 How to Use

### 1. Start the Backend
```bash
uvicorn backend.main:app --reload --port 8000
```

### 2. Register a Project
```bash
curl -X POST http://localhost:8000/projects \
  -H "Content-Type: application/json" \
  -d '{
    "project_name": "Test Afforestation",
    "project_type": "afforestation",
    "location_lat": 12.5,
    "location_lon": 76.5,
    "baseline_start": "2022-01-01",
    "monitoring_end": "2025-12-31"
  }'
```

### 3. Run Agentic Verification

#### **Option A: Single ReAct Agent** (Autonomous reasoning)
```bash
curl -X POST http://localhost:8000/projects/1/verify-agentic
```

This agent will:
- Think about what information it needs
- Decide which tools to use
- Execute actions autonomously
- Reflect on results
- Adjust strategy if needed
- Continue until goal achieved or escalate to human

#### **Option B: Multi-Agent System** (Collaborative agents)
```bash
curl -X POST http://localhost:8000/projects/1/verify-multi-agent
```

This system will:
- Coordinator delegates to specialized agents
- Evidence collector finds and categorizes documents
- Validator checks quality and completeness
- Planner creates action plan for gaps
- Results are synthesized into final report

---

## 📊 API Endpoints

### Core Agentic Endpoints

| Endpoint | Description | Type |
|----------|-------------|------|
| `POST /projects/{id}/verify-agentic` | ReAct agent (autonomous) | Single Agent |
| `POST /projects/{id}/verify-multi-agent` | Multi-agent collaboration | Multi-Agent |
| `GET /projects/{id}/agent-status` | Agent system status | Monitoring |

### Legacy Endpoints (Still Available)

| Endpoint | Description | Type |
|----------|-------------|------|
| `POST /projects/{id}/understand` | Basic understanding | Rule-based |
| `POST /projects/{id}/orchestrate` | LangGraph workflow | Workflow |

---

## 🧪 Testing Agentic Behavior

### Test 1: Autonomous Decision Making
```python
# The agent should figure out its own approach
response = client.post("/projects/1/verify-agentic")

# Check the reasoning trace
reasoning_trace = response.json()["result"]["reasoning_trace"]

# Agent should show different strategies for different projects
# Not just following the same steps every time
```

### Test 2: Learning from Experience
```python
# Run verification on multiple projects
for project_id in [1, 2, 3]:
    client.post(f"/projects/{project_id}/verify-agentic")

# Check memory stats
response = client.get("/projects/1/agent-status")
memory_stats = response.json()["memory"]

# Should show learned patterns
assert memory_stats["learned_patterns"] > 0
```

### Test 3: Multi-Agent Collaboration
```python
response = client.post("/projects/1/verify-multi-agent")
result = response.json()["result"]

# Should involve multiple specialized agents
assert "evidence_collector" in result["agents_involved"]
assert "validator" in result["agents_involved"]
assert "planner" in result["agents_involved"]

# Each agent should contribute
assert result["evidence_found"] is not None
assert result["completeness_score"] is not None
assert result["action_plan"] is not None
```

---

## 🔍 How It Actually Works

### ReAct Agent Loop

```
Iteration 1:
💭 THINK: "I need to understand the project first"
🔧 ACT: read_project_info(project_id=1)
👁️ OBSERVE: {type: "afforestation", location: [12.5, 76.5], ...}
🔍 REFLECT: "Got basic info. Now I should check what documents exist"

Iteration 2:
💭 THINK: "Need to see available evidence documents"
🔧 ACT: list_documents(project_id=1)
👁️ OBSERVE: {count: 3, documents: [...]}
🔍 REFLECT: "Found 3 documents. Should analyze their content"

Iteration 3:
💭 THINK: "Should search for baseline evidence specifically"
🔧 ACT: search_documents(query="baseline vegetation")
👁️ OBSERVE: {documents: ["Baseline survey shows..."]}
🔍 REFLECT: "Found baseline! Progress is good. Check other categories"

... continues until goal achieved or max iterations
```

### Multi-Agent Coordination

```
Coordinator Agent:
  ↓
  ├─→ Evidence Collector Agent
  │   "Find and categorize all evidence"
  │   Returns: {categories_found: [...]}
  │
  ├─→ Validator Agent
  │   "Check quality and completeness"
  │   Returns: {completeness_score: 0.67, missing: [...]}
  │
  └─→ Planner Agent (if needed)
      "Create plan for missing evidence"
      Returns: {action_plan: [...]}

Final Report: Synthesized from all agent results
```

---

## 📈 Monitoring Agent Performance

### Check Agent Status
```bash
curl http://localhost:8000/projects/1/agent-status
```

Response:
```json
{
  "project_id": 1,
  "agent_system": {
    "coordinator": "active",
    "available_agents": ["evidence_collector", "validator", "planner"],
    "llm_backend": {
      "backend": "ollama",
      "model": "llama3.1:8b",
      "available": true
    }
  },
  "memory": {
    "short_term_items": 15,
    "working_memory_keys": 8,
    "learned_patterns": 3,
    "episodic_memories": 12
  },
  "action_history": {
    "total_actions": 45,
    "successful_actions": 42,
    "failed_actions": 3,
    "agents_involved": ["evidence_collector", "validator", "planner", "react_agent"]
  }
}
```

---

## 🎯 Real-World Example

### Scenario: Incomplete Project

```bash
# Register project with only 2 documents
POST /projects
{
  "name": "Incomplete Test",
  "type": "afforestation",
  ...
}

# Upload only 2 documents
POST /projects/1/documents
[proposal.pdf, monitoring.pdf]

# Run agentic verification
POST /projects/1/verify-multi-agent
```

**Agent Behavior:**
1. **Evidence Collector** finds only 2 categories
2. **Validator** flags 4 missing categories (67% incomplete)
3. **Planner** creates action plan:
   - Priority 1: Get baseline evidence (critical)
   - Priority 1: Get land documentation (critical)
   - Priority 2: Get satellite data (medium)
   - Priority 2: Get boundary coordinates (medium)

**Result:**
```json
{
  "decision": "CONDITIONAL - Needs additional evidence",
  "completeness_score": 0.33,
  "evidence_missing": [
    "baseline_evidence",
    "land_documentation",
    "satellite_observation",
    "project_boundary"
  ],
  "action_plan": [
    {
      "category": "baseline_evidence",
      "priority": "HIGH",
      "actions": [
        "Obtain pre-project land cover assessment",
        "Request historical vegetation surveys",
        "Query satellite imagery from baseline period"
      ],
      "timeline": "5-7 days"
    },
    ...
  ]
}
```

---

## 💡 Tips for Best Results

### 1. Use Ollama for Full Reasoning
- Install Ollama + Llama 3.1
- Agent will generate natural language thoughts
- Better at handling novel situations

### 2. Without Ollama, Still Agentic
- Uses intelligent rule-based reasoning
- Makes decisions based on observations
- Adapts to different project states
- Learns patterns over time

### 3. Monitor Agent Learning
- Check memory stats after each verification
- Review action history
- Look for learned patterns

### 4. Trust the Agent
- Don't micromanage - let it figure out the approach
- Review reasoning trace to understand decisions
- Provide feedback through escalations

---

## 🔬 Testing True Agentic Behavior

### What Makes It Agentic?

Run this test:
```python
# Create 3 different project scenarios
projects = [
    {"docs": ["proposal.pdf"], "expected": "search for more"},
    {"docs": ["proposal.pdf", "baseline.pdf", "monitoring.pdf"], "expected": "validate"},
    {"docs": [], "expected": "escalate or request"}
]

for p in projects:
    result = verify_project(p)
    # Agent should use DIFFERENT approaches for each
    # Not follow same steps blindly
```

**Agentic Signs:**
- ✅ Different actions for different situations
- ✅ Explains reasoning for each decision
- ✅ Learns from previous projects
- ✅ Can handle unexpected scenarios
- ✅ Escalates when uncertain

**Not Agentic:**
- ❌ Always does same steps
- ❌ No explanation of decisions
- ❌ Doesn't adapt to novel situations
- ❌ Can't handle unexpected input

---

## 🎓 Advanced Features

### 1. Memory Consolidation
```python
from backend.services.agent_memory import AgentMemory

memory = AgentMemory(db)
patterns = memory.consolidate_learnings()

# Agent learns: "When missing baseline, searching satellite data works 80% of time"
```

### 2. Similar Project Recall
```python
# Agent recalls: "I've seen a similar project before..."
similar = memory.recall_similar_projects(
    situation_keywords=["missing", "baseline", "afforestation"],
    limit=5
)

# Uses past experience to guide current decisions
```

### 3. Agent Performance Insights
```python
insights = memory.get_insights_for_agent("evidence_collector")

# Shows:
# - Success rate
# - Most common actions
# - Improvement suggestions
```

---

## 🚀 What's Next?

### Current Capabilities
✅ Autonomous reasoning (ReAct)
✅ Multi-agent collaboration  
✅ Memory and learning  
✅ Tool selection  
✅ Self-reflection  
✅ Pattern recognition  
✅ Works offline (no API)

### Future Enhancements
- [ ] More specialized agents (satellite analyzer, legal reviewer)
- [ ] Agent-to-agent negotiation
- [ ] Continuous learning from all projects
- [ ] Natural language interaction
- [ ] Visual reasoning with images
- [ ] Real-time collaboration with humans

---

## 📚 Key Files

| File | Purpose |
|------|---------|
| `backend/agents/react_agent.py` | ReAct autonomous agent |
| `backend/agents/multi_agent_system.py` | Multi-agent coordinator |
| `backend/services/local_llm.py` | Local LLM integration |
| `backend/services/agent_memory.py` | Memory and learning |
| `backend/routers/projects.py` | API endpoints |

---

## ✅ Verification Checklist

Is your system truly agentic? Check these:

- [ ] Agent makes its own decisions (not hardcoded)
- [ ] Different approaches for different scenarios
- [ ] Explains reasoning in natural language
- [ ] Learns from experience over time
- [ ] Can handle novel situations not seen before
- [ ] Collaborates with other agents
- [ ] Self-corrects when mistakes happen
- [ ] Escalates when uncertain

If all checked ✅ → **TRUE AGENTIC AI SYSTEM!** 🎉

---

**You now have a production-ready agentic AI system that truly thinks and acts autonomously!** 🤖🚀
