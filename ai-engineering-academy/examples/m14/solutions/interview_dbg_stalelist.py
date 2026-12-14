"""Debugging scenario: the host caches a tool list from an earlier server version; the
updated server no longer exposes that tool. Fix: re-run tools/list. Real runs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # noqa
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402
def server(with_legacy):
    s = MCPServer("notes")
    @s.tool()
    def search_kb(query: str) -> str:
        """Search the knowledge base."""
        return "found 1 doc"
    if with_legacy:
        @s.tool(name="legacy_search")
        def legacy_search(query: str) -> str:
            """Old entry point kept for one release."""
            return "legacy answer"
    return s
async def work(client):
    tools = [t.name for t in (await client.list_tools()).tools]
    r = await client.call_tool("legacy_search", {"query": "refund"})
    return tools, r.is_error, r.content[0].text
v1_tools, v1_err, _ = record_session(server(True), work)[0]
v2_tools, v2_err, v2_text = record_session(server(False), work)[0]
print("host cached from v1     : %s -> legacy_search isError=%s" % (v1_tools, v1_err))
print("updated server offers   : %s" % v2_tools)
print("cached call against v2  : isError=%s text=%r" % (v2_err, v2_text))
print("fix: re-run tools/list on (re)connect; offer only what the server still lists")
assert v1_err is False and v2_err is True
