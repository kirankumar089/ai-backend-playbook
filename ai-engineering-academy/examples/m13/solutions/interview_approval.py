import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import ScriptedModel
from offline_agents.loop import run_agent
from offline_agents import tools as T

T.reset()
run = run_agent(ScriptedModel([{"tool": ("issue_refund", {"ticket_id": "T-00001", "amount": 25})}, "done"]), "refund", approve=lambda name, args: False)
assert not T.LEDGER
assert any("declined" in e.get("result", "") for e in run.events)
print("approval denied; dangerous action did not execute")
