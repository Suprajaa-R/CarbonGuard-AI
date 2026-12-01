# CarbonGuard AI - Complete AI Implementation Guide

## 🚀 Overview

CarbonGuard AI now features a **complete AI-powered agent system** with:
- ✅ Anthropic Claude LLM integration
- ✅ ChromaDB vector database for semantic document search
- ✅ LangGraph state machine orchestration
- ✅ Multi-agent workflow automation
- ✅ Adaptive evidence collection planning

---

## 📦 New Dependencies

Added to `requirements.txt`:
```
anthropic>=0.18.0
langchain>=0.1.0
langchain-community>=0.0.20
langchain-anthropic>=0.1.0
langgraph>=0.0.20
chromadb>=0.4.22
pypdf>=3.17.0
python-docx>=1.1.0
tiktoken>=0.5.2
```

Install with:
```bash
pip install -r requirements.txt
```

---

## 🔑 Configuration

### Required Environment Variables

Update your `.env` file:

```bash
# Anthropic API Key (required for AI features)
ANTHROPIC_API_KEY=sk-ant-your-actual-api-key-here

# Other existing config...
DATABASE_URL=sqlite:///./carbonguard.db
GEE_MOCK=true
SATELLITE_BUFFER_METERS=500
MAX_REPLAN_CYCLES=3
BACKEND_URL=http://127.0.0.1:8000
```

**Get your Anthropic API key:**
1. Visit https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new key and copy it to your `.env` file

---

## 🏗️ Architecture Components

### 1. **Document Processor** (`backend/services/document_processor.py`)

**Features:**
- Extracts text from PDF and DOCX files
- Chunks documents for efficient processing
- Stores embeddings in ChromaDB vector database
- Semantic search over project documents

**Usage:**
```python
from backend.services.document_processor import DocumentProcessor

processor = DocumentProcessor()

# Process and store document
result = processor.process_and_store_document(
    doc_id=1,
    project_id=123,
    file_path="./storage/1/proposal.pdf",
    doc_type="project_proposal"
)

# Query documents semantically
results = processor.query_project_documents(
    project_id=123,
    query="What is the baseline vegetation status?",
    n_results=5
)
```

---

### 2. **Enhanced Project Understanding Agent** (`backend/agents/project_understanding_agent.py`)

**Capabilities:**
- Rule-based document classification (baseline)
- AI-powered semantic analysis using Claude
- Vector store integration for document retrieval
- Evidence category mapping

**Features:**
- Uses Claude 3.5 Sonnet for intelligent document understanding
- Queries ChromaDB to retrieve relevant document excerpts
- Analyzes documents against evidence categories
- Falls back to rule-based classification if LLM unavailable

**Example Output:**
```json
{
  "project_type": "afforestation",
  "monitoring_period_start": "2022-01-01",
  "monitoring_period_end": "2025-12-31",
  "available_evidence": [
    "project_boundary",
    "project_documentation",
    "monitoring_evidence"
  ],
  "missing_evidence": [
    "baseline_evidence",
    "satellite_observation",
    "land_documentation"
  ],
  "reasoning": "Analyzed project registration metadata and 3 document(s) using AI-powered semantic analysis..."
}
```

---

### 3. **LangGraph Orchestrator** (`backend/agents/langgraph_orchestrator.py`)

**State Machine Workflow:**

```
┌─────────────────────┐
│ Understand Project  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Assess Evidence    │
└──────────┬──────────┘
           │
      ┌────┴────┐
      │ Complete?│
      └────┬────┘
           │
    ┌──────┴──────┐
    │             │
    NO           YES
    │             │
    ▼             ▼
┌────────────┐  ┌────────────┐
│Plan        │  │Validate    │
│Collection  │  │Evidence    │
└─────┬──────┘  └─────┬──────┘
      │               │
      ▼               ▼
┌────────────┐  ┌────────────┐
│Collect     │  │Generate    │
│Evidence    │  │Report      │
└─────┬──────┘  └─────┬──────┘
      │               │
      ▼               ▼
┌────────────┐     [END]
│Validate    │
└─────┬──────┘
      │
  ┌───┴───┐
  │Gaps?  │
  └───┬───┘
      │
   ┌──┴──┐
   │     │
  YES   NO
   │     │
   ▼     ▼
┌──────┐  [REPORT]
│Replan│
└──┬───┘
   │
   │ < MAX_REPLANS?
   │
   ▼
[Escalate to Human]
```

**Key Features:**
- **Conditional routing** based on state
- **Replan logic** with configurable max cycles (default: 3)
- **Automatic human escalation** when limits reached
- **Audit trail** logging for all decisions
- **Claude LLM** for adaptive planning

---

### 4. **API Endpoints**

#### **POST /projects/{project_id}/understand**
Triggers AI-powered project understanding agent.

**Response:**
```json
{
  "project_type": "afforestation",
  "available_evidence": ["project_boundary", "project_documentation"],
  "missing_evidence": ["baseline_evidence", "satellite_observation"],
  "reasoning": "AI analysis summary..."
}
```

#### **POST /projects/{project_id}/orchestrate**
Executes complete LangGraph workflow.

**Response:**
```json
{
  "status": "success",
  "project_id": 1,
  "workflow_result": {
    "final_phase": "report_generated",
    "decision": "ready_for_review",
    "replan_count": 0,
    "execution_log": [
      "Understanding: Analyzed 3 documents...",
      "Assessment: 50% complete, 3 gaps",
      "Plan created for 3 gaps",
      "Evidence collection triggered",
      "Validation passed: All evidence complete",
      "Final report generated"
    ]
  }
}
```

---

## 🎮 Frontend Usage

### Agent Activity Tab

The Streamlit frontend now includes an interactive **Agent Activity** tab with:

1. **Project Understanding Button**
   - Triggers AI-powered document analysis
   - Shows available vs missing evidence
   - Displays reasoning from Claude LLM

2. **LangGraph Workflow Button**
   - Executes complete orchestration workflow
   - Shows final phase and decision
   - Displays full execution log

3. **Evidence Category Reference**
   - Lists all 6 canonical categories
   - Explains what each category means

**To Use:**
1. Register a project with documents
2. Go to "Agent Activity" tab
3. Select project from dropdown
4. Click "Run Project Understanding Agent" or "Run Full LangGraph Workflow"
5. View AI-powered analysis results

---

## 🧪 Testing

### Run AI Agent Tests

```bash
pytest tests/test_ai_agents.py -v
```

**Test Coverage:**
- ✅ Document processor initialization
- ✅ Project understanding with LLM integration
- ✅ LangGraph workflow execution
- ✅ Document processing with mock files
- ✅ Vector store querying
- ✅ Agent audit trail logging
- ✅ Replan limit enforcement
- ✅ Evidence category validation

### Run All Tests

```bash
pytest tests/ -v
```

---

## 🔧 Development Mode

### Without Anthropic API Key

The system gracefully degrades:
- Uses rule-based document classification
- Skips LLM-powered semantic analysis
- Orchestrator escalates planning to human
- All other features work normally

### With Anthropic API Key

Full AI capabilities:
- Claude-powered document understanding
- Semantic vector search
- AI-generated collection plans
- Complete LangGraph orchestration

---

## 📊 Evidence Categories (Canonical)

| Category | Description | Sources |
|----------|-------------|---------|
| `project_boundary` | Geographic boundaries, coordinates | GPS data, maps, coordinates |
| `project_documentation` | Project description, methodology | Proposals, design docs |
| `baseline_evidence` | Pre-project land cover | Historical surveys, imagery |
| `monitoring_evidence` | Current monitoring data | Field reports, measurements |
| `satellite_observation` | Remote sensing data | NDVI, satellite imagery |
| `land_documentation` | Land rights, tenure | Deeds, ownership docs |

---

## 🔐 Security & Best Practices

### API Key Management
- ✅ Never commit API keys to version control
- ✅ Use `.env` file (excluded in `.gitignore`)
- ✅ Rotate keys periodically
- ✅ Use separate keys for dev/prod

### Vector Database
- ChromaDB data stored in `./chroma_db/` (gitignored)
- Persistent across server restarts
- Can be cleared by deleting the directory

### Rate Limiting
- Claude API has rate limits based on tier
- Implement caching for repeated queries
- Consider using batch processing for large datasets

---

## 🚀 Next Steps

### Immediate:
1. Get Anthropic API key and add to `.env`
2. Run `pip install -r requirements.txt`
3. Test with sample project and documents

### Future Enhancements:
- [ ] Implement satellite data integration (Google Earth Engine)
- [ ] Add more specialized agents (NDVI analysis, validation)
- [ ] Enhance report generation with templates
- [ ] Add streaming responses for real-time feedback
- [ ] Implement agent-to-agent communication
- [ ] Add human-in-the-loop feedback mechanisms

---

## 📚 References

- **LangGraph Documentation:** https://python.langchain.com/docs/langgraph
- **Anthropic Claude API:** https://docs.anthropic.com/
- **ChromaDB Documentation:** https://docs.trychroma.com/
- **LangChain Documentation:** https://python.langchain.com/

---

## ❓ Troubleshooting

### Issue: "Module not found" errors
**Solution:** Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: LLM analysis not working
**Solution:** Check that `ANTHROPIC_API_KEY` is set in `.env` file

### Issue: ChromaDB errors
**Solution:** Delete `./chroma_db/` directory and restart

### Issue: Workflow stuck in replan loop
**Solution:** Check `MAX_REPLAN_CYCLES` setting (default: 3)

---

## 💡 Tips

- Start with mock API key for testing (system will fallback gracefully)
- Use real API key for production/demo scenarios
- Monitor ChromaDB size if processing many large documents
- Check agent_actions table in DB for complete audit trail
- Use Streamlit interface for quick testing and demos

---

**Status:** ✅ **Fully Implemented and Ready for Use**

All AI components are now operational with proper LLM integration, vector database, and LangGraph orchestration!
