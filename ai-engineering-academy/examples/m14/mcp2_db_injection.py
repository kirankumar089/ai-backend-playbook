"""mcp2_db_injection: SQL injection through a TOOL ARGUMENT, then the parameterised fix.

A model writes the argument; a tool author writes the SQL. When the argument is glued
into the SQL text, whatever the model (or an attacker whispering to it) sends becomes
part of the query. Run offline: sqlite3 in memory. Run from examples/m14."""
import sqlite3

DB = sqlite3.connect(":memory:")
DB.execute("CREATE TABLE tickets (id TEXT, subject TEXT, status TEXT, priority TEXT)")
DB.executemany("INSERT INTO tickets VALUES (?,?,?,?)", [
    ("T-00001", "cannot log in", "open", "high"),
    ("T-00002", "export button broken", "open", "urgent"),
    ("T-00003", "billing question", "closed", "low"),
])


def query_vulnerable(ticket_id):  # BAD: the argument is glued into the SQL text
    sql = f"SELECT id, subject FROM tickets WHERE id = '{ticket_id}'"
    return DB.execute(sql).fetchall()


def query_safe(ticket_id):  # GOOD: the argument travels as a value, never as SQL
    sql = "SELECT id, subject FROM tickets WHERE id = ?"
    return DB.execute(sql, (ticket_id,)).fetchall()


attack = "T-00001' OR '1'='1"
print("attack string :", attack)
print("built SQL      :", "SELECT id, subject FROM tickets WHERE id = '%s'" % attack)
print("vulnerable     : %d rows -> %s" % (len(query_vulnerable(attack)), query_vulnerable(attack)))
print("safe           : %d rows -> %s" % (len(query_safe(attack)), query_safe(attack)))
print("safe, honest id: %s" % (query_safe("T-00002"),))
