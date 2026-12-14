import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent

def redact(text):
    return text.replace("sk-test-secret", "[REDACTED]")

run_id = "run-001"
clock = iter([10, 15, 20, 27])
run = run_agent(RuleAgentModel(), "What is the refund request deadline?", max_steps=3)
def duration(clock):
    start = next(clock, 0)
    end = next(clock, start)
    return max(0, end - start)

lines = [f"{run_id} {event['kind']} latency_ms={duration(clock)}" for event in run.events]
log = redact(" ".join(lines) + " sk-test-secret")
assert "sk-test-secret" not in log and "[REDACTED]" in log
print("trace formatted with run ID and deterministic clock; secret redacted")
