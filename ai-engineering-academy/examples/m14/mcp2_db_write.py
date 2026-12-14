"""mcp2_db_write: write tools are approval-gated ON THE CLIENT - the host asks a human
before sending tools/call; the server cannot enforce this. Offline sqlite3 in memory."""
import sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError            # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402

DB = sqlite3.connect(":memory:", check_same_thread=False)  # the MCP SDK runs tools in worker threads
DB.execute("CREATE TABLE tickets (id TEXT, status TEXT)")
DB.executemany("INSERT INTO tickets VALUES (?,?)", [("T-00001", "open"), ("T-00002", "open")])
s = MCPServer("meridian-db")

@s.tool()
def close_ticket(ticket_id: str) -> str:
    """Mark a ticket closed. CHANGES STATE: gate this behind human approval on the client."""
    if not ticket_id.startswith("T-0000"):
        raise ToolError("ticket_id must look like T-00001, got %r" % ticket_id)
    DB.execute("UPDATE tickets SET status='closed' WHERE id=?", (ticket_id,))
    return "closed " + ticket_id

def snapshot():
    return DB.execute("SELECT id, status FROM tickets ORDER BY id").fetchall()

async def work(client):  # the host's approval gate runs BEFORE tools/call is sent
    args = {"ticket_id": "T-00001"}
    out = []
    for approve in (lambda: False, lambda: True):
        if approve():
            r = await client.call_tool("close_ticket", args)
            out.append((r.content[0].text, snapshot()))
        else:
            out.append(("DENIED by approval gate - never sent", snapshot()))
    return out

(denied, denied_rows), (ran, ran_rows) = record_session(s, work)[0]
print("gate says no : %s | rows %s" % (denied, denied_rows))
print("gate says yes: %s | rows %s" % (ran, ran_rows))
