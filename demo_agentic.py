"""
Demo Script: TRUE Agentic AI in Action
Run this to see autonomous agent reasoning
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def demo_agentic_ai():
    print_section("🤖 CARBONGUARD AGENTIC AI DEMO")
    
    # Step 1: Create a test project
    print_section("Step 1: Register Test Project")
    project_data = {
        "project_name": "Amazon Reforestation Demo",
        "project_type": "reforestation",
        "location_lat": -3.4653,
        "location_lon": -62.2159,
        "baseline_start": "2021-01-01",
        "monitoring_end": "2025-12-31"
    }
    
    response = requests.post(f"{BASE_URL}/projects", json=project_data)
    if response.status_code == 201:
        project = response.json()
        project_id = project["project_id"]
        print(f"✅ Project created: {project['project_name']} (ID: {project_id})")
    else:
        print(f"❌ Error: {response.text}")
        return
    
    time.sleep(1)
    
    # Step 2: Run SINGLE AUTONOMOUS AGENT
    print_section("Step 2: Run Single ReAct Agent (Autonomous)")
    print("The agent will:")
    print("  💭 THINK about what information it needs")
    print("  🔧 ACT by using appropriate tools")
    print("  👁️ OBSERVE the results")
    print("  🔍 REFLECT on progress")
    print("  🎯 DECIDE next actions autonomously\n")
    
    response = requests.post(f"{BASE_URL}/projects/{project_id}/verify-agentic")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Agent completed!\n")
        print(f"Agent Type: {result['agent_type']}")
        print(f"LLM Backend: {result['llm_backend']['description']}")
        print(f"\nResult:")
        print(f"  Status: {result['result']['status']}")
        print(f"  Iterations: {result['result']['iterations']}")
        print(f"  Decision: {result['result']['decision']}")
        
        print(f"\n📋 Agent's Reasoning Trace:")
        for i, trace in enumerate(result['result']['reasoning_trace'], 1):
            print(f"  {i}. Action: {trace['action']}")
            print(f"     Reflection: {trace['reflection']}\n")
    else:
        print(f"❌ Error: {response.text}")
    
    time.sleep(2)
    
    # Step 3: Run MULTI-AGENT SYSTEM
    print_section("Step 3: Run Multi-Agent System (Collaborative)")
    print("Multiple specialized agents will collaborate:")
    print("  📊 Evidence Collector - Finds and categorizes documents")
    print("  ✅ Validator - Checks quality and completeness")
    print("  📋 Planner - Creates action plan for gaps\n")
    
    response = requests.post(f"{BASE_URL}/projects/{project_id}/verify-multi-agent")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Multi-agent system completed!\n")
        print(f"System Type: {result['system_type']}")
        print(f"Agents Used: {', '.join(result['agents_used'])}")
        
        res = result['result']
        print(f"\nFinal Report:")
        print(f"  Decision: {res['decision']}")
        print(f"  Completeness: {res['completeness_score']:.1%}")
        print(f"  Evidence Found: {', '.join(res['evidence_found']) if res['evidence_found'] else 'None'}")
        print(f"  Evidence Missing: {', '.join(res['evidence_missing']) if res['evidence_missing'] else 'None'}")
        
        if res['action_plan']:
            print(f"\n📋 Action Plan:")
            for i, plan in enumerate(res['action_plan'], 1):
                print(f"  {i}. {plan['category']} (Priority: {plan['priority']})")
                print(f"     Timeline: {plan['timeline']}")
                for action in plan['actions'][:2]:
                    print(f"     - {action}")
    else:
        print(f"❌ Error: {response.text}")
    
    time.sleep(1)
    
    # Step 4: Check Agent Status
    print_section("Step 4: Check Agent Status & Learning")
    
    response = requests.get(f"{BASE_URL}/projects/{project_id}/agent-status")
    
    if response.status_code == 200:
        status = response.json()
        print("🤖 Agent System Status:")
        print(f"  LLM Backend: {status['agent_system']['llm_backend']['description']}")
        print(f"  Available Agents: {', '.join(status['agent_system']['available_agents'])}")
        
        print(f"\n🧠 Memory Statistics:")
        mem = status['memory']
        print(f"  Short-term items: {mem['short_term_items']}")
        print(f"  Working memory keys: {mem['working_memory_keys']}")
        print(f"  Learned patterns: {mem['learned_patterns']}")
        print(f"  Episodic memories: {mem['episodic_memories']}")
        
        print(f"\n📊 Action History:")
        hist = status['action_history']
        print(f"  Total actions: {hist['total_actions']}")
        print(f"  Successful: {hist['successful_actions']}")
        print(f"  Failed: {hist['failed_actions']}")
        print(f"  Agents involved: {', '.join(hist['agents_involved'])}")
    else:
        print(f"❌ Error: {response.text}")
    
    # Summary
    print_section("✅ DEMO COMPLETE")
    print("What Just Happened:")
    print("  1. ✅ Autonomous agent reasoned about what to do")
    print("  2. ✅ Multiple agents collaborated on verification")
    print("  3. ✅ System learned from experience")
    print("  4. ✅ Memory system tracks patterns")
    print(f"\nProject ID {project_id} is now ready for review!")
    print("\n🎯 This is TRUE AGENTIC AI - not just scripted code!")


if __name__ == "__main__":
    try:
        demo_agentic_ai()
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Cannot connect to backend")
        print("Make sure the backend is running:")
        print("  uvicorn backend.main:app --reload --port 8000")
    except Exception as e:
        print(f"\n❌ Error: {e}")
