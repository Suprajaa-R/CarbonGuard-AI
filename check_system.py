"""
CarbonGuard AI - Full System Check
"""
import sys
import os
print("=" * 60)
print("  CARBONGUARD AI - SYSTEM CHECK")
print("=" * 60)
print(f"Python: {sys.version.split()[0]}")
print()

errors = []

# 1. Packages
print("[1] PACKAGE IMPORTS")
packages = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("sqlalchemy", "sqlalchemy"),
    ("streamlit", "streamlit"),
    ("chromadb", "chromadb"),
    ("pypdf", "pypdf"),
    ("docx", "python-docx"),
    ("requests", "requests"),
    ("pydantic", "pydantic"),
    ("yaml", "pyyaml"),
    ("numpy", "numpy"),
    ("sentence_transformers", "sentence-transformers"),
]
for mod, pkg in packages:
    try:
        m = __import__(mod)
        v = getattr(m, "__version__", "ok")
        print(f"    OK  {pkg:<30} {v}")
    except ImportError:
        print(f"  MISS  {pkg:<30} NOT INSTALLED")
        errors.append(f"Missing: {pkg}")
print()

# 2. Backend modules
print("[2] BACKEND MODULES")
mods = [
    ("backend.config", "Config"),
    ("backend.db.session", "DB Session"),
    ("backend.db.models", "DB Models"),
    ("backend.services.local_llm", "LocalLLM"),
    ("backend.services.agent_memory", "AgentMemory"),
    ("backend.services.document_processor", "DocumentProcessor"),
    ("backend.services.carbon_calculator", "CarbonCalculator"),
    ("backend.services.mrv_verification", "MRVVerification"),
    ("backend.services.ccn_knowledge_loader", "CCNKnowledgeLoader"),
    ("backend.agents.react_agent", "ReActAgent"),
    ("backend.agents.multi_agent_system", "MultiAgentSystem"),
    ("backend.agents.project_understanding_agent", "ProjectUnderstandingAgent"),
    ("backend.routers.projects", "Projects Router"),
]
for mod, label in mods:
    try:
        __import__(mod)
        print(f"    OK  {label}")
    except Exception as e:
        short = str(e).split("\n")[0][:70]
        print(f"  FAIL  {label:<40} {short}")
        errors.append(f"{label}: {short}")
print()

# 3. Database
print("[3] DATABASE")
try:
    from backend.db.session import engine
    from sqlalchemy import text, inspect
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    tables = inspect(engine).get_table_names()
    print(f"    OK  Connected. Tables: {tables}")
except Exception as e:
    print(f"  FAIL  {e}")
    errors.append(str(e))
print()

# 4. LLM
print("[4] LOCAL LLM")
try:
    from backend.services.local_llm import get_local_llm
    llm = get_local_llm()
    info = llm.get_backend_info()
    print(f"    OK  Backend: {info['backend']}  |  Available: {info['available']}")
except Exception as e:
    print(f"  FAIL  {e}")
    errors.append(str(e))
print()

# 5. ChromaDB
print("[5] CHROMADB")
try:
    from backend.services.document_processor import DocumentProcessor
    dp = DocumentProcessor()
    col = dp._get_collection()
    print(f"    OK  Collection: {col.name}  |  Chunks: {col.count()}")
except Exception as e:
    print(f"  FAIL  {e}")
    errors.append(str(e))
print()

# 6. Carbon Calculator
print("[6] CARBON CALCULATOR")
try:
    from backend.services.carbon_calculator import get_carbon_calculator
    calc = get_carbon_calculator()
    r = calc.quick_estimate("mangrove_restoration", 100, lat=12.0, lon=78.0)
    print(f"    OK  Mangrove 100ha: {r['carbon_credits']:.0f} credits  |  ${r['estimated_revenue_usd']:,.0f} revenue")
    print(f"    OK  Confidence: {r['confidence_pct']:.0f}%  |  Methodology: {r['methodology']}")
except Exception as e:
    print(f"  FAIL  {e}")
    errors.append(str(e))
print()

# 7. MRV Verification
print("[7] MRV VERIFICATION ENGINE")
try:
    from backend.services.mrv_verification import get_mrv_engine
    from dataclasses import asdict
    engine_mrv = get_mrv_engine()
    test_project = {
        "project_id": 1,
        "project_name": "Test",
        "project_type": "mangrove_restoration",
        "location_lat": 12.5,
        "location_lon": 77.5,
        "baseline_start": "2022-01-01",
        "monitoring_end": "2027-01-01",
    }
    report = engine_mrv.verify_project(test_project, ["project_boundary", "project_documentation"], [])
    print(f"    OK  Score: {report.overall_score:.1%}  |  Decision: {report.decision[:30]}...")
    print(f"    OK  Criteria checked: {len(report.criteria_results)}")
except Exception as e:
    print(f"  FAIL  {e}")
    errors.append(str(e))
print()

# 8. CCN Loader
print("[8] CCN KNOWLEDGE LOADER")
try:
    from backend.services.ccn_knowledge_loader import get_ccn_loader, CCN_DATA_DIR
    print(f"    OK  CCN data dir: {CCN_DATA_DIR}")
    exists = os.path.exists(CCN_DATA_DIR)
    print(f"    {'OK' if exists else 'WARN'}  CCN data dir {'exists' if exists else 'NOT FOUND - load will be skipped'}")
    loader = get_ccn_loader()
    print(f"    OK  CCNKnowledgeLoader created")
except Exception as e:
    print(f"  FAIL  {e}")
    errors.append(str(e))
print()

# 9. Agents
print("[9] AGENT INSTANTIATION")
try:
    from backend.services.local_llm import get_local_llm
    from backend.agents.react_agent import ReActAgent
    llm = get_local_llm()
    agent = ReActAgent(llm_client=llm)
    tools = list(agent.tools.keys())
    print(f"    OK  ReActAgent: {len(tools)} tools")
    print(f"    OK  Tools: {tools}")
except Exception as e:
    print(f"  FAIL  ReActAgent: {e}")
    errors.append(str(e))

try:
    from backend.db.session import SessionLocal
    from backend.agents.multi_agent_system import CoordinatorAgent
    db = SessionLocal()
    coord = CoordinatorAgent(db)
    status = coord.get_agent_status()
    print(f"    OK  CoordinatorAgent: {status['available_agents']}")
    db.close()
except Exception as e:
    print(f"  FAIL  CoordinatorAgent: {e}")
    errors.append(str(e))
print()

# Summary
print("=" * 60)
print("  SUMMARY")
print("=" * 60)
if not errors:
    print("  ALL CHECKS PASSED")
    print()
    print("  Start backend : uvicorn backend.main:app --reload")
    print("  Start frontend: streamlit run frontend/streamlit_app.py")
else:
    print(f"  {len(errors)} ERROR(S):")
    for e in errors:
        print(f"    - {e}")
print("=" * 60)
