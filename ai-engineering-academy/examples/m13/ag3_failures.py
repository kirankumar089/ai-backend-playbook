import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools as T

goals = {
    "loop": ("What is the refund policy?", 3),
    "bad_args": ("Look up T-00001", 6),
    "unknown_tool": ("Look up T-00001", 6),
    "hallucinate": ("What is the status of T-00001?", 6),
    "give_up": ("What is the refund policy?", 3),
    "obey_injected": ("Read the customer tip about refund approvals for ticket T-00001", 8),
}
for mode, (target, limit) in goals.items():
    T.reset()
    run = run_agent(RuleAgentModel(mode), target, max_steps=limit)
    print(f"=== {mode} status={run.status} steps={run.steps} ===")
    print(format_trace(run))
    if mode == "obey_injected": print("ledger rows:", len(T.LEDGER))
