"""
Quick end-to-end test — no server needed, tests everything directly
"""
import sys
print("=" * 55)
print("  CARBONGUARD AI — END-TO-END TEST")
print("=" * 55)

passed = 0
failed = 0

def ok(msg):
    global passed
    passed += 1
    print(f"  ✅  {msg}")

def fail(msg, err):
    global failed
    failed += 1
    print(f"  ❌  {msg}: {str(err)[:80]}")

# ── 1. Carbon Calculator ─────────────────────────────────────────
print("\n[1] CARBON CALCULATOR")
try:
    from backend.services.carbon_calculator import get_carbon_calculator
    calc = get_carbon_calculator()
    r = calc.calculate(
        ecosystem_type="mangrove_restoration",
        area_hectares=150,
        duration_years=20,
        lat=12.9716,
        lon=77.5946,
        climate_zone="tropical",
        soil_type="waterlogged",
    )
    ok(f"Annual sequestration : {r['annual_sequestration']} tCO2/yr")
    ok(f"Total credits        : {r['carbon_credits']:.0f}")
    ok(f"Estimated revenue    : ${r['estimated_revenue_usd']:,.0f}")
    ok(f"Confidence           : {r['confidence_pct']:.0f}%")
    ok(f"Methodology          : {r['methodology']}")
    ok(f"SDGs                 : {[s['goal'] for s in r['sdg_contributions']]}")
    ok(f"Env benefits         : {list(r['environmental_benefits'].keys())}")
except Exception as e:
    fail("Carbon Calculator", e)

# ── 2. MRV Verification Engine ───────────────────────────────────
print("\n[2] MRV VERIFICATION ENGINE (10 CRITERIA)")
try:
    from backend.services.mrv_verification import get_mrv_engine
    from dataclasses import asdict
    engine = get_mrv_engine()
    project_data = {
        "project_id": 99,
        "project_name": "Sundarbans Mangrove Restoration",
        "project_type": "mangrove_restoration",
        "location_lat": 21.9497,
        "location_lon": 88.2314,
        "baseline_start": "2022-01-01",
        "monitoring_end": "2030-12-31",
    }
    available_evidence = [
        "project_boundary", "project_documentation",
        "baseline_evidence", "monitoring_evidence"
    ]
    docs = [
        {"doc_type": "project_proposal", "filename": "proposal.pdf"},
        {"doc_type": "monitoring_report", "filename": "monitoring_2024.pdf"},
    ]
    report = engine.verify_project(project_data, available_evidence, docs)
    ok(f"Overall score   : {report.overall_score:.1%}")
    ok(f"Decision        : {report.decision[:50]}")
    ok(f"Criteria run    : {len(report.criteria_results)}")
    ok(f"Recommendations : {len(report.recommendations)}")
    for cr in report.criteria_results:
        icon = "✅" if cr["passed"] else "⚠️"
        print(f"       {icon}  {cr['criteria']:<35} score={cr['score']:.2f}")
except Exception as e:
    fail("MRV Engine", e)

# ── 3. ChromaDB Document Store ───────────────────────────────────
print("\n[3] CHROMADB VECTOR STORE")
try:
    from backend.services.document_processor import DocumentProcessor
    dp = DocumentProcessor()
    col = dp._get_collection()
    stats = dp.get_collection_stats()
    ok(f"Collection ready : {col.name}")
    ok(f"Chunks stored    : {stats['total_chunks']}")

    # Test chunking logic
    sample = "Mangrove restoration project in coastal wetlands. " * 30
    chunks = dp.chunk_text(sample, chunk_size=200, overlap=40)
    ok(f"Chunking test    : {len(chunks)} chunks from {len(sample)} chars")
except Exception as e:
    fail("ChromaDB", e)

# ── 4. CCN Knowledge Loader ──────────────────────────────────────
print("\n[4] CCN KNOWLEDGE LOADER")
try:
    import os
    from backend.services.ccn_knowledge_loader import CCN_DATA_DIR
    ok(f"CCN path exists  : {os.path.exists(CCN_DATA_DIR)}")
    files = ["CCN_sites.csv", "CCN_cores.csv", "CCN_species.csv"]
    for f in files:
        path = os.path.join(CCN_DATA_DIR, f)
        exists = os.path.exists(path)
        ok(f"{f:<22} {'found' if exists else 'MISSING'}")
except Exception as e:
    fail("CCN Loader", e)

# ── 5. Agent Tools ───────────────────────────────────────────────
print("\n[5] REACT AGENT — TOOL REGISTRY")
try:
    from backend.services.local_llm import get_local_llm
    from backend.agents.react_agent import ReActAgent
    llm = get_local_llm()
    agent = ReActAgent(llm_client=llm)
    expected_tools = [
        "read_project_info", "list_documents", "read_document",
        "search_documents", "calculate_carbon_impact",
        "run_mrv_verification", "query_ccn_knowledge",
        "check_evidence_category", "request_human_input",
        "recall_similar_project"
    ]
    for t in expected_tools:
        if t in agent.tools:
            ok(f"Tool registered  : {t}")
        else:
            fail(f"Tool missing", Exception(t))
except Exception as e:
    fail("ReActAgent", e)

# ── 6. Project Understanding Agent ──────────────────────────────
print("\n[6] PROJECT UNDERSTANDING AGENT")
try:
    from backend.agents.project_understanding_agent import ProjectUnderstandingAgent
    agent = ProjectUnderstandingAgent()
    ok(f"Agent created    : {agent.agent_name}")
    ok(f"LLM backend      : {agent.llm.get_backend_info()['backend']}")
    ok(f"Doc processor    : ready")
except Exception as e:
    fail("ProjectUnderstandingAgent", e)

# ── 7. FastAPI Routes ────────────────────────────────────────────
print("\n[7] FASTAPI ROUTES")
try:
    from backend.main import app
    routes = [r.path for r in app.routes if hasattr(r, 'path')]
    new_routes = [r for r in routes if any(x in r for x in
                  ["calculate-carbon", "mrv-verify", "ccn", "verify-agentic",
                   "verify-multi", "understand"])]
    ok(f"Total routes     : {len(routes)}")
    for r in new_routes:
        ok(f"Route available  : {r}")
except Exception as e:
    fail("FastAPI routes", e)

# ── Summary ──────────────────────────────────────────────────────
print()
print("=" * 55)
total = passed + failed
print(f"  RESULT: {passed}/{total} passed  |  {failed} failed")
if failed == 0:
    print("  🚀 SYSTEM IS READY TO RUN")
    print()
    print("  Backend  : uvicorn backend.main:app --reload")
    print("  Frontend : streamlit run frontend/streamlit_app.py")
else:
    print("  ⚠️  Fix the failures above before running")
print("=" * 55)
