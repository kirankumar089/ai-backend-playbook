"""Interview exercise 1: expose a tool that rejects a bad argument with a message the
model can act on (ToolError), through a real MCP client."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError            # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402

s = MCPServer("exercise")


@s.tool()
def lookup_ticket(ticket_id: str) -> str:
    """Look up one ticket by its id, for example T-00001."""
    if not (ticket_id.startswith("T-") and ticket_id[2:].isdigit()):
        # a plain ValueError would reach the model only as "Error executing tool lookup_ticket"
        raise ToolError("ticket_id must look like T-00001, got %r" % ticket_id)
    return "status of %s: closed" % ticket_id

async def work(client):
    ok = await client.call_tool("lookup_ticket", {"ticket_id": "T-00001"})
    bad = await client.call_tool("lookup_ticket", {"ticket_id": "nope"})
    return ok.is_error, ok.content[0].text, bad.is_error, bad.content[0].text


ok_err, ok_text, bad_err, bad_text = record_session(s, work)[0]
print("honest id  : isError=%s text=%s" % (ok_err, ok_text))
print("bad id     : isError=%s text=%s" % (bad_err, bad_text))
assert bad_err and "must look like T-00001" in bad_text
