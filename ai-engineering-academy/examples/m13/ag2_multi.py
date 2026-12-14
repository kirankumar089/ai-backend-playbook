from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools as T

def worker(name, goal, allowed):
    schemas = [s for s in T.SCHEMAS if s["name"] in allowed]
    worker_model = RuleAgentModel(name=name)
    run = run_agent(worker_model, goal, tools=schemas)
    print("AGENT", name, "allowed", ",".join(allowed), "calls", run.steps,
          "tool_calls", run.tool_calls, "input_tokens", run.usage["input_tokens"])
    for line in format_trace(run).splitlines():
        print(name + " | " + line)
    return run.final

ticket = worker("ticket-worker", "Look up ticket T-00001", {"lookup_ticket"})
policy = worker("policy-worker", "What is the refund request deadline?", {"search_kb"})
print("SUPERVISOR handoff ticket:", ticket[:35] + "...")
print("SUPERVISOR handoff policy:", policy[:35] + "...")
print("HANDOFF LOSS: ticket detail omitted:", ticket[35:])
combined = run_agent(RuleAgentModel(name="single-agent"),
                     "What is the refund request deadline for ticket T-00001?")
print("SINGLE agent calls:", combined.steps)
print("MULTI arithmetic: 2 workers x 2 calls = 4 model calls")
print("COST SHAPE: multi 4 vs single", combined.steps, "calls; not a quality comparison")
