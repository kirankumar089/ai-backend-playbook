"""Reference solution for the integrations exercise: a search_tickets tool that is
parameterised, clamped and reports failures the model can act on, plus a containment
helper; search_tickets is exposed through a real MCP server. Run from solutions/."""
import sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mcp.server.mcpserver import MCPServer                        # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError            # noqa: E402
from offline_agents.mcp_wire import record_session                # noqa: E402

DB = sqlite3.connect(":memory:", check_same_thread=False)
DB.execute("CREATE TABLE tickets (id TEXT, subject TEXT, status TEXT)")
DB.executemany("INSERT INTO tickets VALUES (?,?,?)", [
    ("T-00001", "cannot log in", "open"), ("T-00002", "export button broken", "open"),
    ("T-00003", "login loop on sso", "open"), ("T-00004", "billing question", "closed")])
STATUSES = ("open", "closed")


def search_tickets(fragment: str, status: str = "open", limit: int = 10) -> list:
    """Return at most `limit` tickets whose subject contains `fragment` (limit clamped to 50)."""
    if status not in STATUSES:
        raise ToolError("status must be one of %s, got %r" % (STATUSES, status))
    limit = max(1, min(limit, 50))
    rows = DB.execute("SELECT id, subject FROM tickets WHERE status = ? AND subject LIKE ? ORDER BY id LIMIT ?",
                      (status, "%" + fragment + "%", limit)).fetchall()
    return [{"id": r[0], "subject": r[1]} for r in rows]


def inside_root(root, name):  # from the file-system shape: resolve, then require containment
    return (Path(root) / name).resolve().is_relative_to(Path(root).resolve())


def check():
    assert search_tickets("log in") == [{"id": "T-00001", "subject": "cannot log in"}]
    assert search_tickets("x' OR '1'='1") == []          # injection is data now, not SQL
    assert len(search_tickets("", limit=999)) == 3       # limit clamped to 50, only 3 open
    assert inside_root(".", "notes/../solutions/mcp2_integration_solution.py")
    assert not inside_root(".", "../secret.txt")


async def work(client):
    ok = await client.call_tool("search_tickets", {"fragment": "log in"})
    bad = await client.call_tool("search_tickets", {"fragment": "x", "status": "deleted"})
    return ok.is_error, bad.is_error, bad.content[0].text


if __name__ == "__main__":
    check()
    print("local checks passed (injection string returns 0 rows, limit clamped, containment works)")
    s = MCPServer("meridian-db")
    s.tool()(search_tickets)
    ok_err, bad_err, bad_text = record_session(s, work)[0]
    print("through MCP: search isError=%s; bad status isError=%s text=%s" % (ok_err, bad_err, bad_text))
