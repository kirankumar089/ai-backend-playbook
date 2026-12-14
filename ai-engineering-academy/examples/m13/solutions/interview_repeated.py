import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent

run = run_agent(RuleAgentModel("loop"), "What is the refund policy?", max_steps=3)
names = [e["name"] for e in run.events if e["kind"] == "tool"]
assert len(names) != len(set(names))
print("repeated tool call detected:", names[0])
