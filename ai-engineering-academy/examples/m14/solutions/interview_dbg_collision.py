"""Debugging scenario: two MCP servers expose a tool with the SAME NAME; a host that
merges tool lists into one dict keyed by name lets the second silently replace the first.
Fix: key tools by server AND name, or refuse the collision at connect time. Real runs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402

def server(name, desc):
    s = MCPServer(name)

    @s.tool(name="search", description=desc)
    def search(query: str) -> str:
        """search"""
        return "%s answered %r" % (name, query)
    return s

async def work(client):
    r = await client.call_tool("search", {"query": "refund policy"})
    return [t.name for t in (await client.list_tools()).tools], r.content[0].text
names_a, text_a = record_session(server("help-center", "Search the help centre."), work)[0]
names_b, text_b = record_session(server("tickets", "Search old tickets."), work)[0]
naive = {}
naive.update({"search": "help-center"})
naive.update({"search": "tickets"})  # the collision: same key, the second write wins silently
print("server A offers %s, and answers: %s" % (names_a, text_a))
print("server B offers %s, and answers: %s" % (names_b, text_b))
print("naive host merge keeps only   : %s" % naive["search"])
print("fix: store tools as server:name pairs, or refuse the second 'search' at connect time")
