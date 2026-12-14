# Offline agent toolkit (stand-ins for the Phase 4 lessons)

Everything here runs with no key, no network and no GPU. **None of it is a language model.** The "model" is a set of hand-written rules; the tools are plain Python over the invented Meridian data. What you can study is the part around the model: the loop, the messages, tool calls, errors, step limits, approval gates, traces, and the Model Context Protocol (MCP) wire format. What you cannot study here is how a real model decides, plans badly, or misuses a tool in a new way.

| File | What it is |
|---|---|
| `agent_model.py` | `ScriptedModel` (plays a fixed script) and `RuleAgentModel` (picks the next action by rule; modes: normal, loop, bad_args, unknown_tool, obey_injected, hallucinate, give_up). Both return Anthropic-Messages-shaped replies, so they also work behind `offline_llm.server.FakeServer` with the real `anthropic` client. |
| `tools.py` | Six tools (`lookup_ticket`, `search_kb`, `read_doc`, `calculator`, `draft_reply`, `issue_refund`), their JSON schemas, `validate_args`, and `call_tool`, which turns every failure into an observation. `SIDE_EFFECTS` marks which tools read, write or are dangerous. |
| `loop.py` | `run_agent(...)`: the smallest honest agent loop, with `max_steps`, `policy`, `approve` and a trace (`format_trace`). |
| `mcp_wire.py` | A real MCP server and client (the `mcp` package) joined in memory, with every JSON-RPC message recorded. |
| `selftest_agents.py` | Checks all of the above. Run it from this folder. |

Install: `python -m pip install -r requirements/phase4.txt` (adds `mcp`, `a2a-sdk` and `langgraph` to phase 3). Not tested on Windows.
