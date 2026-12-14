"""
mcp_wire: run a REAL MCP server and a REAL MCP client (the `mcp` package) in one process and record every JSON-RPC message between them. (Coordinator-owned.)

    from offline_agents.mcp_wire import meridian_server, record_session
    server = meridian_server()                     # an MCPServer with tools, a resource and a prompt over the Meridian data
    log = record_session(server, lambda client: ...)   # run an async function against a connected client; returns the recorded messages

Nothing leaves the process: the client and server talk through in-memory streams. The recorded messages are the real ones the SDK produced, so a lesson can print
them and explain each field. MCP is JSON-RPC 2.0; on this specification revision (2026-07-28, see the lessons) a request carries its protocol version and the
client's capabilities in `_meta` and there is no initialize handshake.

`format_log(log)` prints one compact line per message, with the long `_meta` block replaced by `_meta{...}` unless full=True.
"""
import asyncio
import json
import logging
import sys
from pathlib import Path

import anyio

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp.client import Client  # noqa: E402
from mcp.client._memory import InMemoryTransport  # noqa: E402
from mcp.server.mcpserver import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError as McpToolError  # noqa: E402

from offline_agents import tools as T  # noqa: E402


def meridian_server(name="meridian-support"):
    """An MCP server exposing the read-only Meridian tools, one resource (a policy document) and one prompt."""
    s = MCPServer(name)

    @s.tool()
    def lookup_ticket(ticket_id: str) -> dict:
        """Look up one support ticket by its id (for example T-00001)."""
        try:
            return T.lookup_ticket(ticket_id)
        except T.ToolError as e:
            # Only the SDK's own ToolError carries its message to the model; any other exception reaches the model as a generic line
            # ("Error executing tool lookup_ticket") and the real text stays in the server's log. Re-raise as the SDK's ToolError.
            raise McpToolError(str(e)) from e

    @s.tool()
    def search_kb(query: str, k: int = 3) -> str:
        """Search the Meridian help-centre documents; returns 'doc_id | title: first sentence' lines."""
        try:
            return T.search_kb(query, k)
        except T.ToolError as e:
            raise McpToolError(str(e)) from e

    @s.resource("meridian://policy/{doc_id}")
    def policy(doc_id: str) -> str:
        """The full text of one help-centre document."""
        try:
            return T.read_doc(doc_id)
        except T.ToolError as e:
            raise McpToolError(str(e)) from e

    @s.prompt()
    def triage(ticket_text: str) -> str:
        """A reusable instruction for triaging a ticket."""
        return f"Classify this support ticket as urgent or not urgent and say why in one sentence:\n{ticket_text}"

    return s


class _Tee:
    """Wrap a transport so every message passing through it is copied into `log` (direction, message)."""

    def __init__(self, inner, log):
        self.inner, self.log = inner, log

    async def __aenter__(self):
        r, w = await self.inner.__aenter__()
        log = self.log

        class R:
            def __init__(s, st): s.st = st
            async def __aenter__(s): await s.st.__aenter__(); return s
            async def __aexit__(s, *a): return await s.st.__aexit__(*a)
            def __getattr__(s, n): return getattr(s.st, n)
            def __aiter__(s): return s
            async def __anext__(s):
                try: m = await s.st.receive()
                except anyio.EndOfStream: raise StopAsyncIteration
                log.append(("server->client", m)); return m
            async def receive(s):
                m = await s.st.receive(); log.append(("server->client", m)); return m

        class W:
            def __init__(s, st): s.st = st
            async def __aenter__(s): await s.st.__aenter__(); return s
            async def __aexit__(s, *a): return await s.st.__aexit__(*a)
            def __getattr__(s, n): return getattr(s.st, n)
            async def send(s, m): log.append(("client->server", m)); await s.st.send(m)

        return R(r), W(w)

    async def __aexit__(self, *a):
        return await self.inner.__aexit__(*a)


def _plain_logging():
    """The SDK formats its server log with `rich` when that package happens to be installed (timestamps, columns) and plainly otherwise.
    Use one plain format so a script prints the same lines on every machine, with or without `rich`."""
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(message)s"))
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def record_session(server, work):
    """Connect a real client to `server` in memory, run `await work(client)`, and return (result_of_work, [(direction, json_dict), ...])."""
    _plain_logging()
    log = []

    async def main():
        async with Client(_Tee(InMemoryTransport(server), log)) as client:
            return await work(client)

    result = asyncio.run(main())
    msgs = []
    for d, m in log:
        body = getattr(m, "message", m)
        try:
            msgs.append((d, json.loads(body.model_dump_json(by_alias=True, exclude_none=True))))
        except Exception:
            msgs.append((d, {"repr": repr(body)}))
    return result, msgs


def format_log(msgs, full=False, width=200):
    lines = []
    for i, (d, m) in enumerate(msgs, 1):
        m = json.loads(json.dumps(m))
        if not full:
            for holder in (m.get("params"), m.get("result")):
                if isinstance(holder, dict) and "_meta" in holder:
                    holder["_meta"] = "{...}"
        s = json.dumps(m, sort_keys=True, separators=(",", ":"))
        lines.append(f"{i:>2} {d:<14} {s[:width]}" + ("..." if len(s) > width else ""))
    return "\n".join(lines)
