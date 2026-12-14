"""mcp2_db_server: a read-only MCP server around an sqlite database - parameterised SQL,
a clamped row limit, the schema as a resource, ToolError the model can act on. Offline."""
import sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError            # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402

STATUSES = ("open", "closed")
DB = sqlite3.connect(":memory:", check_same_thread=False)  # the MCP SDK runs tools in worker threads
DB.execute("CREATE TABLE tickets (id TEXT, subject TEXT, status TEXT)")
DB.executemany("INSERT INTO tickets VALUES (?,?,?)", [("T-0000%d" % i, "subject %d" % i, "open" if i % 2 else "closed") for i in range(1, 9)])
s = MCPServer("meridian-db")

@s.tool()
def top_tickets(status: str, limit: int = 5) -> list:
    """Return at most `limit` tickets with the given status, newest first (limit clamped to 50)."""
    if status not in STATUSES:
        raise ToolError("status must be one of %s, got %r" % (STATUSES, status))
    limit = max(1, min(limit, 50))
    rows = DB.execute("SELECT id, subject FROM tickets WHERE status = ? ORDER BY id LIMIT ?",
                      (status, limit)).fetchall()
    return [{"id": r[0], "subject": r[1]} for r in rows]

@s.resource("db://schema")
def schema() -> str:
    """The CREATE TABLE statement of the support database."""
    return "CREATE TABLE tickets (id TEXT, subject TEXT, status TEXT)"

async def work(client):
    ok = await client.call_tool("top_tickets", {"status": "open", "limit": 2})
    bad = await client.call_tool("top_tickets", {"status": "deleted"})
    return ok.content[0].text, bad.content[0].text, (await client.read_resource("db://schema")).contents[0].text
ok_text, bad_text, schema_text = record_session(s, work)[0]
print("top_tickets(2) : isError=False text=%s" % ok_text.replace("\n", " "))
print("bad status      : isError=True  text=%s" % bad_text)
print("schema resource : %s" % schema_text)
