"""Quick validation of all agents and orchestrator pipeline."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agents.orchestrator import OrchestratorAgent

print("=" * 60)
print("  AetherFlow Agent Validation")
print("=" * 60)

# Initialize orchestrator (creates all sub-agents)
orch = OrchestratorAgent()
print("\n✅ Orchestrator initialized")

# Agent status
status = orch.get_agent_status()
for agent, state in status.items():
    icon = "🟢" if state == "active" or state is True else "🟡"
    print(f"   {icon} {agent}: {state}")

# Intent classification tests
print("\n🧪 Testing Intent Classification (Rule-Based):")
tests = [
    ("add task buy groceries", "task", "taskmaster"),
    ("show my tasks", "task", "taskmaster"),
    ("complete task #3", "task", "taskmaster"),
    ("task summary", "task", "taskmaster"),
    ("schedule meeting tomorrow at 2pm", "calendar", "chronos"),
    ("today's schedule", "calendar", "chronos"),
    ("check availability", "calendar", "chronos"),
    ("save note about project architecture", "data", "datavault"),
    ("search notes about design", "data", "datavault"),
    ("show analytics dashboard", "data", "datavault"),
    ("hello", "general", "none"),
    ("how are you", "general", "none"),
]

passed = 0
for msg, expected_intent, expected_agent in tests:
    result = orch._rule_based_classify(msg)
    intent_ok = result["intent"] == expected_intent
    agent_ok = result["sub_agent"] == expected_agent
    icon = "✅" if (intent_ok and agent_ok) else "❌"
    if intent_ok and agent_ok:
        passed += 1
    print(f"   {icon} '{msg[:40]:<40s}' → {result['intent']:<10s} ({result['sub_agent']}) [{result['confidence']:.2f}]")

print(f"\n📊 Results: {passed}/{len(tests)} passed")

# Sub-agent action detection tests
print("\n🧪 Testing Sub-Agent Action Detection:")

from app.agents.taskmaster import TaskMasterAgent
from app.agents.chronos import ChronosAgent
from app.agents.datavault import DataVaultAgent

tm = orch.taskmaster
ch = orch.chronos
dv = orch.datavault

action_tests = [
    (tm, "add task finish report", {}, "create"),
    (tm, "show all tasks", {}, "list"),
    (tm, "complete task #5", {}, "complete"),
    (tm, "task summary", {}, "summary"),
    (ch, "schedule a meeting", {}, "schedule"),
    (ch, "today's schedule", {}, "today"),
    (ch, "upcoming events", {}, "list"),
    (dv, "save note about AI", {}, "save_note"),
    (dv, "find project notes", {}, "search"),
    (dv, "show analytics", {}, "analytics"),
]

action_passed = 0
for agent, msg, params, expected_action in action_tests:
    detected = agent._detect_action(msg, params)
    ok = detected == expected_action
    if ok:
        action_passed += 1
    icon = "✅" if ok else "❌"
    print(f"   {icon} [{agent.name}] '{msg[:35]:<35s}' → action: {detected}")

print(f"\n📊 Results: {action_passed}/{len(action_tests)} passed")

# MCP Tools summary
print("\n🔌 MCP Server Tools:")
from app.mcp_servers.postgres_server import postgres_mcp
from app.mcp_servers.calendar_server import calendar_mcp
from app.mcp_servers.notes_server import notes_mcp

for mcp in [postgres_mcp, calendar_mcp, notes_mcp]:
    tools = mcp.list_tools()
    print(f"   📦 {mcp.name}: {len(tools)} tools")
    for t in tools:
        print(f"      • {t['name']}: {t['description']}")

total = passed + action_passed
total_tests = len(tests) + len(action_tests)
print(f"\n{'=' * 60}")
print(f"  TOTAL: {total}/{total_tests} tests passed")
print(f"  {'🎉 ALL TESTS PASSED!' if total == total_tests else '⚠️ Some tests failed'}")
print(f"{'=' * 60}")
