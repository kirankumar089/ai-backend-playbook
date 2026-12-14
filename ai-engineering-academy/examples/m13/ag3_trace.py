import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent

def redact(value):
    return value.replace("sk-test-secret", "[REDACTED]")

run_id = "run-001"
clock = iter([10, 15, 20, 27])
run = run_agent(RuleAgentModel(), "What is the refund request deadline?", max_steps=3)
print("run_id:", run_id)
for event in run.events:
    start = next(clock, 0)
    end = next(clock, start)
    latency = max(0, end - start)
    safe_result = redact(str(event.get("result", "")) + " sk-test-secret")
    print(f"{event['kind']} latency_ms={latency} result={safe_result[:42]}")
