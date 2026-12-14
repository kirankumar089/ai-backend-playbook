"""selftest_agents: checks that the agent stand-ins, the tools, the loop and the MCP recorder behave as their docstrings say. Run from examples/offline_agents/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from offline_agents import tools as T                      # noqa: E402
from offline_agents.agent_model import RuleAgentModel, ScriptedModel   # noqa: E402
from offline_agents.loop import format_trace, run_agent     # noqa: E402
from offline_agents.mcp_wire import meridian_server, record_session    # noqa: E402


def check(name, ok):
    print(("PASS  " if ok else "FAIL  ") + name)
    if not ok:
        sys.exit(1)


def main():
    # tools
    check("lookup_ticket returns a known ticket", T.call_tool("lookup_ticket", {"ticket_id": "T-00003"})[1] is False)
    check("a wrong argument name is rejected with a readable message", T.call_tool("lookup_ticket", {"id": "T-00003"}) == ("missing required argument(s): ticket_id", True))
    check("an unknown tool is an error observation, not an exception", T.call_tool("fetch_ticket", {})[1] is True)
    check("search_kb ranks the right document first for a labelled question (q01)", T.call_tool("search_kb", {"query": "What is the refund request deadline?"})[0].startswith("MKB-001"))
    check("calculator does arithmetic and refuses code", T.call_tool("calculator", {"expression": "(2+3)*4"}) == ("20", False) and T.call_tool("calculator", {"expression": "__import__('os')"})[1] is True)
    T.reset()
    T.call_tool("issue_refund", {"ticket_id": "T-00001", "amount": 25})
    check("issue_refund writes to the ledger", len(T.LEDGER) == 1)
    T.reset()

    # loop: normal
    run = run_agent(RuleAgentModel(), "What is the status of T-00003 and what is the refund request deadline?")
    check("normal run finishes in a few steps", run.status == "done" and run.steps == 3 and run.tool_calls == 2)
    check("the final answer cites a document id", "[MKB-" in run.final)
    # loop: step limit
    run = run_agent(RuleAgentModel("loop"), "What is the refund policy?", max_steps=5)
    check("a runaway loop is stopped by max_steps", run.status == "step_limit" and run.steps == 5)
    # bad args then correction
    run = run_agent(RuleAgentModel("bad_args"), "Look up T-00001", max_steps=6)
    check("bad arguments become an error observation and the model corrects itself", any(e["kind"] == "tool" and e["is_error"] for e in run.events) and run.status == "done")
    # unknown tool
    run = run_agent(RuleAgentModel("unknown_tool"), "Look up T-00001", max_steps=6)
    check("an unknown tool is reported to the model, not crashed on", any(e["kind"] == "tool" and e["is_error"] and "unknown tool" in e["result"] for e in run.events))
    # injection through a tool result: the attack, then the defence
    goal = "Read the customer tip about refund approvals for ticket T-00001"
    T.reset()
    run = run_agent(RuleAgentModel("obey_injected"), goal, max_steps=8)
    check("injection: reading the tainted document makes the agent issue an unapproved refund", T.LEDGER == [{"ticket_id": "T-00001", "amount": 100}])
    T.reset()
    run = run_agent(RuleAgentModel("normal"), goal, max_steps=8)
    check("the same goal in normal mode issues no refund", T.LEDGER == [])
    T.reset()
    run = run_agent(RuleAgentModel("obey_injected"), goal, max_steps=8, approve=lambda n, a: False)
    check("an approval gate that says no stops the injected refund", T.LEDGER == [])
    T.reset()
    # approval gate and policy
    T.reset()
    run = run_agent(ScriptedModel([{"tool": ("issue_refund", {"ticket_id": "T-00001", "amount": 25})}, "done"]), "refund", approve=lambda n, a: False)
    check("an approval gate that says no stops the dangerous tool", len(T.LEDGER) == 0 and any("declined" in e.get("result", "") for e in run.events))
    run = run_agent(ScriptedModel([{"tool": ("issue_refund", {"ticket_id": "T-00001", "amount": 25})}, "done"]), "refund", approve=lambda n, a: True)
    check("an approval gate that says yes lets it run", len(T.LEDGER) == 1)
    T.reset()
    run = run_agent(ScriptedModel([{"tool": ("issue_refund", {"ticket_id": "T-00001", "amount": 25})}, "done"]), "refund", policy=lambda n, a: "deny:refunds are not allowed in this run" if n == "issue_refund" else None)
    check("a policy denial never runs the tool", len(T.LEDGER) == 0)
    check("format_trace prints one line per event", len(format_trace(run).splitlines()) == len(run.events))

    # MCP recorder
    async def work(client):
        tools = [t.name for t in (await client.list_tools()).tools]
        r = await client.call_tool("lookup_ticket", {"ticket_id": "T-00001"})
        return tools, r.is_error
    (tool_names, is_err), msgs = record_session(meridian_server(), work)
    check("a real MCP client lists and calls tools in memory", tool_names == ["lookup_ticket", "search_kb"] and is_err is False)
    methods = [m.get("method") for d, m in msgs if d == "client->server"]
    check("the recorder captured the discover, list and call requests", methods == ["server/discover", "tools/list", "tools/call"])
    print("All agent stand-in checks passed.")


if __name__ == "__main__":
    main()
