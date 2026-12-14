import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools


def main():
    for mode in ("bad_args", "unknown_tool"):
        tools.reset()
        run = run_agent(RuleAgentModel(mode), "Look up ticket T-00001", max_steps=4)
        print(f"mode={mode}; status={run.status}; steps={run.steps}")
        print(format_trace(run))
    print("schema error:", tools.validate_args("lookup_ticket", {"id": "T-00001"}))
    print("side effects:", ", ".join(f"{n}={v}" for n, v in tools.SIDE_EFFECTS.items()))
    tools.reset()
    for _ in range(2):
        text, error = tools.call_tool("issue_refund", {"ticket_id": "T-00001", "amount": 25})
        print("retry:", text, "error=", error)
    print("ledger entries after two non-idempotent attempts:", len(tools.LEDGER))
    tools.reset()
    result, _ = tools.call_tool("search_kb", {"query": "refund", "k": 3})
    print("three-result text chars:", len(result))
    tools.reset()
    gated = run_agent(RuleAgentModel(), "Issue a refund for ticket T-00001", max_steps=4, approve=lambda name, args: False)
    print("dangerous action after approval denied:", gated.status, "ledger entries:", len(tools.LEDGER))
    tools.reset()


if __name__ == "__main__":
    main()
