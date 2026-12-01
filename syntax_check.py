import ast
files = [
    'backend/agents/project_understanding_agent.py',
    'backend/agents/document_intelligence_agent.py',
    'backend/agents/react_agent.py',
    'backend/agents/multi_agent_system.py',
    'backend/agents/knowledge_agent.py',
    'backend/agents/langgraph_orchestrator.py',
    'backend/agents/geo_agent.py',
    'backend/agents/satellite_agent.py',
    'backend/agents/contradiction_agent.py',
    'backend/agents/reflection_agent.py',
    'backend/services/carbon_calculator.py',
    'backend/services/mrv_verification.py',
    'backend/services/document_processor.py',
    'backend/services/local_llm.py',
    'backend/routers/projects.py',
    'frontend/streamlit_app.py',
    'run_test_cases.py',
]
errors = []
for f in files:
    try:
        ast.parse(open(f, encoding='utf-8').read())
        print(f'  OK  {f}')
    except SyntaxError as e:
        print(f' ERR  {f}  -- line {e.lineno}: {e.msg}')
        errors.append((f, e.lineno, e.msg))
print()
if errors:
    print(f'SYNTAX ERRORS: {len(errors)}')
    for f, l, m in errors:
        print(f'  {f}:{l} -- {m}')
else:
    print('ALL FILES SYNTAX OK')
