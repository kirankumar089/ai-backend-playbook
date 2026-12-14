import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import ScriptedModel
from offline_agents.loop import run_agent

run = run_agent(ScriptedModel([{"tool": ("search_kb", {"query": "refund"})}]), "refund", max_steps=1)
assert run.status == "step_limit" and run.steps == 1
print("max_steps=1 stops after one model turn")
