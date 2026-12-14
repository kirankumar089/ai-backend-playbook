"""Interview exercise 4: a parameterised query tool over sqlite3 - the argument is data,
never SQL text - plus a clamped row limit."""
import sqlite3

DB = sqlite3.connect(":memory:")
DB.execute("CREATE TABLE tickets (id TEXT, subject TEXT, status TEXT)")
DB.executemany("INSERT INTO tickets VALUES (?,?,?)",
               [("T-00001", "cannot log in", "open"), ("T-00002", "export broken", "open")])


def query(status, limit=10):
    limit = max(1, min(limit, 50))
    return DB.execute("SELECT id, subject FROM tickets WHERE status = ? LIMIT ?", (status, limit)).fetchall()


print("honest call        :", query("open"))
print("injection argument :", query("open' OR '1'='1"))
print("clamped limit      :", len(query("open", limit=999)))
assert query("open' OR '1'='1") == [] and len(query("open", limit=999)) == 2
