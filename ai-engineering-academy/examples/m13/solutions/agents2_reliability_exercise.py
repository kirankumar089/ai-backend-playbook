from pathlib import Path
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools as T

calls = 0
seen = set()
def guarded(name, args):
    global calls
    key = (name, tuple(sorted(args.items())))
    if key in seen: return "deny: repeated identical call"
    seen.add(key); calls += 1
    if calls >= 2: return "deny: exercise budget reached"
    return None
run = run_agent(RuleAgentModel(mode="loop"), "What is refund deadline?", max_steps=8, policy=guarded)
print("status:", run.status, "steps:", run.steps, "tool calls:", run.tool_calls)
print("policy denied duplicate; hard limit remains max_steps=8")
