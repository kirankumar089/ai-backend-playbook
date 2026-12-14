"""Debugging scenario: a tool raises a plain ValueError and the model never sees the
message; the result is only the generic "Error executing tool ..." line. Fix: ToolError.
The real text lands in the server's log. Real MCP client (mcp 2.3.0)."""
import logging, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # noqa
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError            # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402
class NoTrace(logging.Filter):  # keep the server's one-line log, drop the traceback it prints
    def filter(self, record):
        return record.levelno < logging.ERROR
logging.getLogger("mcp.server.mcpserver.server").addFilter(NoTrace())
def server(fix=False):
    s = MCPServer("dbg")
    @s.tool()
    def lookup_ticket(ticket_id: str) -> str:
        """Look up one ticket by id."""
        if ticket_id.startswith("T-"):
            return "closed"
        raise (ValueError if not fix else ToolError)("ticket_id must look like T-00001, got %r" % ticket_id)
    return s
async def work(client):
    r = await client.call_tool("lookup_ticket", {"ticket_id": "nope"})
    return r.is_error, r.content[0].text
bug_is_err, bug_text = record_session(server(), work)[0]
fix_is_err, fix_text = record_session(server(fix=True), work)[0]
print("plain ValueError : isError=%s text=%r" % (bug_is_err, bug_text))
print("as ToolError     : isError=%s text=%r" % (fix_is_err, fix_text))
assert bug_text == "Error executing tool lookup_ticket" and "must look like" in fix_text
