from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.cost_router_api import open_db, record_usage, rollup

with tempfile.TemporaryDirectory() as folder:
    conn = open_db(Path(folder) / 'ledger.sqlite')
    call = dict(tenant_id='acme', model='small', input_tokens=100, output_tokens=10, now=1_900_000_000)
    first = record_usage(conn, **call)
    second = record_usage(conn, **call)  # retry wrapper wrongly records the same completed call again
    rows = conn.execute('select count(*) from usage').fetchone()[0]
    total = sum(row['mc'] for row in rollup(conn, '2030-03-17'))
    assert rows == 2 and abs(total - 2 * first) < 1e-12 and first == second
print('retry-accounting symptom: one call recorded twice; ledger total doubled')
