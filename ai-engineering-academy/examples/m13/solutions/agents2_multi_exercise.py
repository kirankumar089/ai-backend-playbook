from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools as T

for tool_name in ("lookup_ticket", "search_kb"):
    tool = next(s for s in T.SCHEMAS if s["name"] == tool_name)
    run = run_agent(RuleAgentModel(), "Look up ticket T-00001 and explain refund policy.", tools=[tool])
    print(tool_name, "restricted tools; completed", run.status, "steps", run.steps)
print("one agent, two permissions; no supervisor handoff")
