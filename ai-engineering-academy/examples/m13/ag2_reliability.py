from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools as T

for mode in ("normal", "loop", "bad_args", "unknown_tool", "hallucinate"):
    T.reset()
    goal = "Look up ticket T-00001" if mode in {"bad_args", "unknown_tool"} else "What is the refund request deadline?"
    run = run_agent(RuleAgentModel(mode=mode), goal, max_steps=4)
    print("MODE", mode, "status", run.status, "steps", run.steps,
          "calls", run.tool_calls, "input_tokens", run.usage["input_tokens"])
    print(format_trace(run))

print("BUDGET hand example: 3 calls x (100 + 150 + 200 input tokens) = 450")
print("invented rate: 450 / 1000 x 0.02 credits = 0.009 invented credits")
print("COMPOUND invented p=0.9: n=1 -> 0.900; n=3 -> 0.729; n=5 -> 0.590")
