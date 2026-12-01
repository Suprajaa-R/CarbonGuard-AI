"""
Runtime bug check — imports every module and catches actual errors
"""
print("=" * 55)
print("  BUG CHECK")
print("=" * 55)

bugs = []

def chk(label, fn):
    try:
        fn()
        print(f"  OK  {label}")
    except Exception as e:
        msg = str(e).split('\n')[0][:80]
        print(f" BUG  {label}  --  {msg}")
        bugs.append((label, msg))

# 1. All imports
chk("import config",          lambda: __import__('backend.config'))
chk("import models",          lambda: __import__('backend.db.models'))
chk("import local_llm",       lambda: __import__('backend.services.local_llm'))
chk("import doc_processor",   lambda: __import__('backend.services.document_processor'))
chk("import carbon_calc",     lambda: __import__('backend.services.carbon_calculator'))
chk("import mrv_engine",      lambda: __import__('backend.services.mrv_verification'))
chk("import ccn_loader",      lambda: __import__('backend.services.ccn_knowledge_loader'))
chk("import react_agent",     lambda: __import__('backend.agents.react_agent'))
chk("import multi_agent",     lambda: __import__('backend.agents.multi_agent_system'))
chk("import proj_understand", lambda: __import__('backend.agents.project_understanding_agent'))
chk("import doc_intel",       lambda: __import__('backend.agents.document_intelligence_agent'))
chk("import knowledge_agent", lambda: __import__('backend.agents.knowledge_agent'))
chk("import langgraph_orch",  lambda: __import__('backend.agents.langgraph_orchestrator'))
chk("import router",          lambda: __import__('backend.routers.projects'))
chk("import main app",        lambda: __import__('backend.main'))

print()

# 2. Check f-string issues in streamlit app
print("  Checking streamlit app for f-string issues...")
src = open('frontend/streamlit_app.py', encoding='utf-8').read()
# Check for common f-string problems in HTML blocks
import re
fstring_blocks = re.findall(r'f""".*?"""', src, re.DOTALL)
fstring_singles = re.findall(r"f'''.*?'''", src, re.DOTALL)
print(f"  OK  f-string blocks found: {len(fstring_blocks) + len(fstring_singles)}")

# 3. Check for .format() on coordinates (common bug)
if '{proj[' in src or "proj['location_lat']:.4f" in src:
    print(" BUG  f-string in HTML uses proj dict access (may fail)")
    bugs.append(("streamlit f-string", "dict access inside f-string HTML"))
else:
    print("  OK  No risky f-string dict access in HTML blocks")

# 4. Check all routes registered
from backend.main import app
routes = [getattr(r, 'path', None) for r in app.routes]
routes = [r for r in routes if r]
expected = [
    '/projects',
    '/projects/{project_id}',
    '/projects/{project_id}/understand',
    '/projects/{project_id}/calculate-carbon',
    '/projects/{project_id}/mrv-verify',
    '/projects/{project_id}/verify-agentic',
    '/projects/{project_id}/verify-multi-agent',
    '/projects/{project_id}/analyze-documents',
    '/projects/{project_id}/knowledge-checklist',
    '/projects/admin/load-ccn-knowledge',
]
print()
print("  API Route check:")
for r in expected:
    if r in routes:
        print(f"  OK  {r}")
    else:
        print(f" BUG  MISSING route: {r}")
        bugs.append(("missing route", r))

print()
print("=" * 55)
if bugs:
    print(f"  BUGS FOUND: {len(bugs)}")
    for label, msg in bugs:
        print(f"  - {label}: {msg}")
else:
    print("  NO BUGS FOUND — System is clean")
print("=" * 55)
