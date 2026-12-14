import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools

run = run_agent(RuleAgentModel("hallucinate"), "What is the status of T-00001?", max_steps=3)
observations = [b["content"] for m in run.messages if isinstance(m["content"], list) for b in m["content"] if b["type"] == "tool_result"]
claim = "resolved and closed" in run.final
supported = any("resolved and closed" in item for item in observations)
print("answer claims resolved and closed:", claim)
print("lookup observation supports claim:", supported)
assert claim and not supported
tools.reset()
