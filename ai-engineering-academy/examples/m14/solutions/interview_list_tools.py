"""Interview exercise 2: list a real MCP server's tools through a real client, and print
each tool's name, description and the top-level keys of its input schema."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents.mcp_wire import meridian_server, record_session    # noqa: E402


async def work(client):
    return [{"name": t.name, "description": t.description, "schema_keys": sorted(t.input_schema)}
            for t in (await client.list_tools()).tools]


tools = record_session(meridian_server(), work)[0]
for t in tools:
    print("tool %-14s schema keys %s" % (t["name"], t["schema_keys"]))
    print("   %s" % t["description"])
assert [t["name"] for t in tools] == ["lookup_ticket", "search_kb"]
