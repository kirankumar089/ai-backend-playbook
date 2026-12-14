import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents import tools as T
from offline_agents.agent_model import ScriptedModel, RuleAgentModel
from offline_agents.loop import run_agent, format_trace


def main():
    # Write a strict tool schema and validate args before execution.
    schema = T.SCHEMA_BY_NAME["lookup_ticket"]["input_schema"]
    assert schema["required"] == ["ticket_id"]
    assert T.validate_args("lookup_ticket", {"ticket_id": "T-00001"}) is None
    assert T.validate_args("lookup_ticket", {"id": "T-00001"}) == "missing required argument(s): ticket_id"

    # Bound model turns.  Each requested tool call consumes a turn.
    T.reset()
    bounded = run_agent(ScriptedModel([{"tool": ("search_kb", {"query": "refund"})}]), "refund", max_steps=1)
    assert bounded.status == "step_limit" and bounded.steps == 1

    # Deny a tool in task policy, and detect repeat calls in a trace.
    T.reset()
    denied = run_agent(ScriptedModel([{"tool": ("issue_refund", {"ticket_id": "T-00001", "amount": 25})}, "done"]), "research", policy=lambda n, a: "deny:not research" if n == "issue_refund" else None)
    assert not T.LEDGER and any(e.get("is_error") for e in denied.events if e["kind"] == "tool")
    repeated_run = run_agent(RuleAgentModel("loop"), "What is the refund policy?", max_steps=3)
    repeated = [e["name"] for e in repeated_run.events if e["kind"] == "tool"]
    assert len(repeated) != len(set(repeated))

    # Format trace, then require explicit human approval for a dangerous call.
    assert format_trace(denied).splitlines()
    T.reset()
    gate = run_agent(ScriptedModel([{"tool": ("issue_refund", {"ticket_id": "T-00001", "amount": 25})}, "done"]), "refund", approve=lambda n, a: False)
    assert not T.LEDGER and any("declined" in e.get("result", "") for e in gate.events)
    print("schema=PASS max_steps=PASS policy=PASS repeated_call_check=PASS trace=PASS approval=PASS")


if __name__ == "__main__":
    main()
