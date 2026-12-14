import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents import tools
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent

workflow_calls = 2
run = run_agent(RuleAgentModel(), "What is the status of T-00001?", max_steps=4)
print(f"fixed workflow tool calls={workflow_calls}; model calls=0")
print(f"agent status={run.status}; model calls={run.steps}; tool calls={run.tool_calls}")
assert run.status == "done"
tools.reset()
