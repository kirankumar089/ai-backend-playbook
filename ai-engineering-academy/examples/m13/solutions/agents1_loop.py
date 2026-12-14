import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools

run = run_agent(RuleAgentModel("loop"), "Find refund policy", max_steps=2)
print(f"bounded status={run.status}; model calls={run.steps}; tool calls={run.tool_calls}")
assert run.status == "step_limit" and run.steps == 2
tools.reset()
