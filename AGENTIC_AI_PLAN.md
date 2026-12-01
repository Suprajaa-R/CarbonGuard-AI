# CarbonGuard - True Agentic AI Implementation Plan

## Research Findings

Based on latest research (2024), true agentic AI systems need:

### Core Characteristics of Agentic AI:
1. **Autonomy** - Agent makes independent decisions
2. **Goal-Directed Behavior** - Works toward objectives without step-by-step instructions
3. **Reasoning Loop** - Think → Act → Observe → Reflect cycle
4. **Tool Selection** - Dynamically chooses which tools to use
5. **Memory & Context** - Maintains state across interactions
6. **Self-Correction** - Reviews and improves its own outputs
7. **Planning** - Creates multi-step plans to achieve goals

### What Makes It "Agentic" vs "Just Code":
- **Code**: Fixed if-then logic, predetermined paths
- **Agent**: Reasons about what to do next based on observations

---

## 🏗️ Architecture Plan: ReAct Pattern

### ReAct Loop (Reasoning + Acting):
```
Goal: "Verify this carbon project's evidence"
    ↓
[THINK] What do I need to check first?
    ↓
[ACT] Use document_reader tool
    ↓
[OBSERVE] Found project proposal, missing baseline data
    ↓
[THINK] Need baseline evidence. Where can I find it?
    ↓
[ACT] Use vector_search("baseline vegetation data")
    ↓
[OBSERVE] No baseline data in documents
    ↓
[THINK] Should I request from user or check satellite?
    ↓
[ACT] Use satellite_query tool
    ↓
[OBSERVE] Satellite data available for 2020
    ↓
[THINK] Good! This can serve as baseline
    ↓
[DECIDE] Evidence 60% complete, recommend human review
```

---

## 🛠️ Implementation Components

### 1. Agent Brain (Local LLM)
**Options without API:**
- **Llama 3.1 8B** (via Ollama) - Best for reasoning
- **Mistral 7B** - Fast, good at following instructions
- **Phi-3** - Compact, runs on CPU
- **TinyLlama** - Ultra-lightweight for testing

**Why we need this:**
- Reads observations
- Reasons about next actions
- Decides which tool to use
- Writes structured thoughts

### 2. Agent Memory System
```python
class AgentMemory:
    short_term: List[Action]  # Current task context
    long_term: Dict[str, Any]  # Learned patterns
    episodic: List[Episode]    # Past project experiences
    
    def remember_pattern(self, situation, action, outcome):
        # Learn: "When X happens, doing Y works well"
        pass
    
    def recall_similar(self, current_situation):
        # "I've seen something like this before"
        pass
```

### 3. Tool Registry (Agent's Capabilities)
```python
TOOLS = {
    "read_document": {
        "description": "Extract text from a document file",
        "parameters": {"doc_id": "int"},
        "when_to_use": "Need to see document contents"
    },
    "search_vector_db": {
        "description": "Semantic search across all documents",
        "parameters": {"query": "str"},
        "when_to_use": "Looking for specific information"
    },
    "check_evidence_category": {
        "description": "Verify if evidence type is present",
        "parameters": {"category": "str"},
        "when_to_use": "Assessing evidence completeness"
    },
    "query_satellite_data": {
        "description": "Get NDVI data for location and time",
        "parameters": {"lat": "float", "lon": "float", "date": "str"},
        "when_to_use": "Need vegetation/land cover data"
    },
    "request_human_input": {
        "description": "Ask human for clarification or additional data",
        "parameters": {"question": "str"},
        "when_to_use": "Stuck or need expert judgment"
    }
}
```

### 4. Reasoning Engine
```python
class ReActAgent:
    def run(self, goal: str) -> Result:
        context = self.memory.load_context()
        max_iterations = 10
        
        for i in range(max_iterations):
            # THINK
            thought = self.llm.generate_thought(goal, context, observations)
            
            # Is goal achieved?
            if self.is_goal_met(thought, goal):
                return self.finalize_result()
            
            # ACT - Choose tool
            action = self.llm.select_action(thought, TOOLS)
            
            # EXECUTE
            observation = self.execute_tool(action)
            
            # REFLECT
            reflection = self.llm.reflect_on_outcome(action, observation)
            
            # UPDATE MEMORY
            context.add(thought, action, observation, reflection)
            
            # LEARN
            if reflection.is_useful:
                self.memory.remember_pattern(thought, action, observation)
        
        # If not solved, escalate
        return self.escalate_to_human(context)
```

### 5. Multi-Agent Collaboration
```python
AGENT_ROLES = {
    "evidence_collector": {
        "goal": "Find and categorize all evidence",
        "tools": ["read_document", "search_vector_db", "categorize"]
    },
    "validator": {
        "goal": "Verify evidence quality and completeness",
        "tools": ["check_evidence", "cross_reference", "flag_issues"]
    },
    "planner": {
        "goal": "Create action plan for gaps",
        "tools": ["analyze_gaps", "prioritize", "suggest_actions"]
    },
    "coordinator": {
        "goal": "Orchestrate other agents",
        "tools": ["delegate_task", "merge_results", "make_decision"]
    }
}
```

---

## 📦 Technology Stack (No External APIs)

### Core AI Components:
1. **Ollama** - Run Llama 3.1 locally
2. **LangChain** - Agent framework
3. **ChromaDB** - Vector memory with local embeddings
4. **sentence-transformers** - Local embeddings (all-MiniLM-L6-v2)
5. **spaCy** - NLP for text understanding

### Agent Framework:
- **Custom ReAct Loop** (not just LangGraph workflows)
- **Tool Calling** via function definitions
- **Memory Persistence** in SQLite + ChromaDB
- **Reflection Mechanism** for self-improvement

---

## 🚀 Implementation Phases

### Phase 1: Setup Local LLM (Week 1)
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Download model
ollama pull llama3.1:8b

# Test
ollama run llama3.1:8b "You are an AI agent. What does that mean?"
```

### Phase 2: Build ReAct Engine (Week 1-2)
- [ ] Create ReActAgent class
- [ ] Implement thought generation
- [ ] Add tool selection logic
- [ ] Build observation parser
- [ ] Add reflection mechanism

### Phase 3: Tool Integration (Week 2)
- [ ] Document reader tool
- [ ] Vector search tool
- [ ] Evidence categorizer tool
- [ ] Satellite data simulator
- [ ] Human escalation tool

### Phase 4: Memory System (Week 3)
- [ ] Short-term context (conversation)
- [ ] Long-term patterns (learned rules)
- [ ] Episodic memory (past projects)
- [ ] Memory retrieval system

### Phase 5: Multi-Agent System (Week 3-4)
- [ ] Evidence collector agent
- [ ] Validator agent
- [ ] Planner agent
- [ ] Coordinator agent
- [ ] Agent communication protocol

### Phase 6: Self-Improvement (Week 4)
- [ ] Reflection on failures
- [ ] Pattern learning
- [ ] Performance metrics
- [ ] Adaptive behavior

---

## 💻 Code Example: True Agentic Behavior

```python
class CarbonProjectAgent:
    """
    Autonomous agent that verifies carbon projects
    Uses ReAct pattern: Reason → Act → Observe → Reflect
    """
    
    def __init__(self):
        self.llm = OllamaLLM("llama3.1:8b")
        self.tools = ToolRegistry()
        self.memory = AgentMemory()
    
    def verify_project(self, project_id: int) -> Report:
        """
        Agent autonomously figures out how to verify the project
        No predefined steps - it reasons through the problem
        """
        
        goal = f"Verify carbon project {project_id} has valid evidence for certification"
        
        # Agent maintains its own context
        context = {
            "goal": goal,
            "observations": [],
            "actions_taken": [],
            "reflections": []
        }
        
        # ReAct Loop
        for iteration in range(15):  # Max iterations
            
            # === REASONING PHASE ===
            prompt = f"""
            You are an autonomous AI agent verifying carbon project {project_id}.
            
            Goal: {goal}
            
            Previous observations:
            {self._format_observations(context['observations'])}
            
            Available tools:
            {self._format_tools()}
            
            Think step by step:
            1. What have I learned so far?
            2. What's the next logical step to achieve the goal?
            3. Which tool should I use?
            
            Respond in JSON:
            {{
                "reasoning": "your thought process",
                "next_action": "tool_name",
                "parameters": {{}},
                "expected_outcome": "what you hope to learn"
            }}
            """
            
            # Agent THINKS
            response = self.llm.generate(prompt)
            decision = json.loads(response)
            
            print(f"[THINK] {decision['reasoning']}")
            
            # === ACTING PHASE ===
            action = decision['next_action']
            params = decision['parameters']
            
            print(f"[ACT] Using tool: {action}({params})")
            
            # Agent ACTS
            observation = self.tools.execute(action, params)
            context['observations'].append(observation)
            
            print(f"[OBSERVE] {observation}")
            
            # === REFLECTION PHASE ===
            reflection_prompt = f"""
            You just performed: {action}
            You observed: {observation}
            You expected: {decision['expected_outcome']}
            
            Reflect:
            1. Did you learn what you expected?
            2. Are you closer to the goal?
            3. Should you try something else?
            4. Have you achieved the goal?
            
            JSON response:
            {{
                "goal_achieved": true/false,
                "progress_made": true/false,
                "new_insight": "what you learned",
                "next_strategy": "what to do next"
            }}
            """
            
            reflection = self.llm.generate(reflection_prompt)
            ref_data = json.loads(reflection)
            
            print(f"[REFLECT] {ref_data['new_insight']}")
            
            context['reflections'].append(ref_data)
            
            # === CHECK IF DONE ===
            if ref_data['goal_achieved']:
                print("[COMPLETE] Goal achieved!")
                return self._generate_report(context)
            
            # === LEARN FROM EXPERIENCE ===
            self.memory.store_episode({
                "situation": context['observations'][-1],
                "action": action,
                "outcome": observation,
                "usefulness": ref_data['progress_made']
            })
        
        # If not solved in max iterations, escalate
        return self._escalate_to_human(context)
```

---

## 🎯 Key Differences: Code vs Agent

### Regular Code (What we had before):
```python
def analyze_project(project_id):
    # Step 1: Always read documents
    docs = read_documents(project_id)
    
    # Step 2: Always classify with rules
    categories = classify_documents(docs)
    
    # Step 3: Always check completeness
    if len(categories) < 6:
        return "incomplete"
    else:
        return "complete"
```

### Agentic AI (What we'll build):
```python
def analyze_project(project_id):
    agent = CarbonProjectAgent()
    
    # Agent figures out its own approach:
    # - "Let me check what documents are available"
    # - "Hmm, this one is unclear. Let me search for similar text"
    # - "I found baseline data in the appendix, not the main doc"
    # - "This project is similar to project #42 I verified before"
    # - "Based on patterns, I should prioritize land documentation"
    # - "I'm uncertain about this classification, let me ask human"
    
    return agent.verify_project(project_id)
```

---

## ✅ Success Criteria

### An agent is successful when it can:
1. **Understand goals** in natural language
2. **Plan dynamically** - not following fixed workflow
3. **Use tools creatively** - combine tools in unexpected ways
4. **Learn from experience** - "Last time X worked"
5. **Self-correct** - "That didn't work, try different approach"
6. **Ask for help** - "I need human expertise here"
7. **Explain reasoning** - "I did X because I thought Y"

---

## 🔬 Testing Agentic Behavior

```python
def test_agent_autonomy():
    """Test if agent can solve problems without predefined steps"""
    
    # Test 1: Novel Scenario
    # Agent has never seen this combination before
    project = create_test_project(
        missing_docs=["baseline", "land_rights"],
        has_satellite=True,
        ambiguous_boundaries=True
    )
    
    result = agent.verify_project(project.id)
    
    # Agent should:
    # - Recognize satellite can substitute for baseline
    # - Flag ambiguous boundaries as needing clarification
    # - Prioritize land rights as critical
    # - Create custom plan for this unique situation
    
    assert result.reasoning_trace is not None
    assert "satellite" in result.reasoning_trace  # Agent figured it out
    assert result.custom_plan is not None  # Not using template
```

---

## 📊 Comparison Matrix

| Feature | Regular Code | Workflow (LangGraph) | True Agent |
|---------|-------------|---------------------|------------|
| Follows fixed steps | ✅ | ✅ | ❌ |
| Reasons about actions | ❌ | ⚠️ Limited | ✅ |
| Learns from experience | ❌ | ❌ | ✅ |
| Adapts to novel situations | ❌ | ⚠️ Limited | ✅ |
| Explains decisions | ❌ | ⚠️ Logs | ✅ Natural language |
| Self-corrects mistakes | ❌ | ❌ | ✅ |
| Improvises solutions | ❌ | ❌ | ✅ |
| Works without API | ✅ | ✅ | ✅ (with local LLM) |

---

## 🚀 Next Steps

1. **Install Ollama** and download Llama 3.1
2. **Build ReAct engine** with thought-action-observation loop
3. **Create tool registry** with natural language descriptions
4. **Implement memory system** for learning
5. **Test with real scenarios** that require reasoning
6. **Measure autonomy** - how often does it need human help?

---

## 📚 References

Based on 2024 research:
- ReAct pattern (Reasoning + Acting)
- Multi-agent systems architecture
- Tool-calling LLMs
- Reflection and self-correction
- Memory-augmented agents

**Key Insight from Research:**
> "True agentic frameworks enable autonomy, goal-directed behavior, and self-improvement, allowing AI systems to chart their own course toward achieving objectives."

This is what we'll build! 🎯
