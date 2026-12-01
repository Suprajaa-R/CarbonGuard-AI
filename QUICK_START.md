# CarbonGuard AI - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Get Anthropic API Key
1. Visit https://console.anthropic.com/
2. Sign up or log in
3. Create API key
4. Copy the key

### Step 3: Configure Environment
Edit `.env` file:
```bash
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
DATABASE_URL=sqlite:///./carbonguard.db
SENTINEL_HUB_CLIENT_ID=
SENTINEL_HUB_CLIENT_SECRET=
SATELLITE_BUFFER_METERS=500
MAX_REPLAN_CYCLES=3
BACKEND_URL=http://127.0.0.1:8000
```

Create an OAuth client in the Copernicus Data Space Dashboard and keep its secret in
`.env`. Without both values, satellite fields are returned as unavailable; the app does
not substitute simulated NDVI.

### Step 4: Start Backend
```bash
uvicorn backend.main:app --reload --port 8000
```

Backend will be at: http://127.0.0.1:8000  
API docs at: http://127.0.0.1:8000/docs

### Step 5: Open the HTML/CSS/JavaScript Frontend

The FastAPI server serves the active frontend at http://127.0.0.1:8000/.
Open that URL after starting the backend. `frontend/streamlit_app.py` is legacy and is
not the active user interface.

---

## 📋 Try It Out

### 1. Register a Project
- Go to "Project Registration" tab
- Fill in project details:
  - Name: "Test Afforestation Project"
  - Type: Afforestation
  - Coordinates: 12.5, 76.5
  - Dates: 2022-01-01 to 2025-12-31
- Upload documents (optional)
- Click "Submit Registration"

### 2. Run AI Analysis
- Go to "Agent Activity" tab
- Select your project
- Click "Run Project Understanding Agent"
- See AI-powered document analysis!

### 3. Run Full Workflow
- Click "Run Full LangGraph Workflow"
- Watch the multi-agent orchestration
- View execution log and final decision

---

## 🧪 Run Tests
```bash
pytest tests/ -v
```

To run only AI agent tests:
```bash
pytest tests/test_ai_agents.py -v
```

---

## 📊 What You Get

### Without Anthropic API Key
✅ Basic project registration  
✅ Document upload and storage  
✅ Rule-based evidence classification  
✅ Database operations  
✅ All non-AI features  

### With Anthropic API Key
✅ **All of the above, plus:**  
✅ AI-powered document understanding  
✅ Semantic evidence categorization  
✅ ChromaDB vector search  
✅ LangGraph orchestration  
✅ Adaptive planning and replanning  
✅ Intelligent workflow decisions  

---

## 🎯 Key Endpoints

### Check Health
```bash
curl http://127.0.0.1:8000/health
```

### Create Project
```bash
curl -X POST http://127.0.0.1:8000/projects \
  -H "Content-Type: application/json" \
  -d '{
    "project_name": "Test Project",
    "project_type": "afforestation",
    "location_lat": 12.5,
    "location_lon": 76.5,
    "baseline_start": "2022-01-01",
    "monitoring_end": "2025-12-31"
  }'
```

### Run AI Understanding
```bash
curl -X POST http://127.0.0.1:8000/projects/1/understand
```

### Run Full Workflow
```bash
curl -X POST http://127.0.0.1:8000/projects/1/orchestrate
```

---

## 📁 Project Structure
```
CarbonGuard-AI/
├── backend/
│   ├── agents/
│   │   ├── project_understanding_agent.py  # AI agent
│   │   └── langgraph_orchestrator.py       # Workflow
│   ├── services/
│   │   └── document_processor.py           # Vector DB
│   ├── routers/
│   │   └── projects.py                     # API endpoints
│   ├── db/
│   │   └── models.py                       # Database models
│   └── main.py                             # FastAPI app
├── frontend/
│   └── index.html                          # Active HTML/CSS/JavaScript UI
├── tests/
│   ├── test_ai_agents.py                   # AI tests
│   └── ...
├── requirements.txt                        # Dependencies
├── .env                                    # Config
└── README.md                               # Documentation
```

---

## 🔧 Troubleshooting

### Issue: Import errors
**Fix:** Make sure all dependencies are installed
```bash
pip install -r requirements.txt
```

### Issue: ChromaDB errors
**Fix:** Delete the ChromaDB directory
```bash
rm -rf ./chroma_db/
```

### Issue: LLM not working
**Fix:** Check `.env` has valid `ANTHROPIC_API_KEY`

### Issue: Port already in use
**Fix:** Change port in commands
```bash
uvicorn backend.main:app --reload --port 8001
```

---

## 💡 Tips

1. **Start without API key** to test basic functionality
2. **Use Swagger docs** at `/docs` to explore API
3. **Check database** with SQLite browser to see data
4. **Monitor logs** in terminal for debugging
5. **Test incrementally** - register → understand → orchestrate

---

## 📚 Documentation

- `AI_IMPLEMENTATION.md` - Complete technical guide
- `IMPLEMENTATION_SUMMARY.md` - What was built
- `README.md` - Project overview
- `QUICK_START.md` - This file

---

## 🎉 You're Ready!

Your CarbonGuard AI system is now fully operational with:
✅ Anthropic Claude LLM integration  
✅ ChromaDB vector database  
✅ LangGraph orchestration  
✅ Multi-agent workflows  
✅ Interactive frontend  
✅ Complete testing suite  

**Enjoy building with AI!** 🚀
