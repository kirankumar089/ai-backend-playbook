from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.bg_ingestion_api import open_db, submit_ingest

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    source = root / 'policy.md'
    source.write_text('Refunds are available within 30 days.', encoding='utf-8')
    conn = open_db(root / 'jobs.sqlite')
    first = submit_ingest(conn, source, doc_id='policy', title='Policy', now=lambda: 1.0, store_dir=root / 'files')
    again = submit_ingest(conn, source, doc_id='policy', title='Policy', now=lambda: 2.0, store_dir=root / 'files')
    assert first['job_id'] == again['job_id']
    assert conn.execute('select count(*) from jobs').fetchone()[0] == 1
print('duplicate upload reuses one queued job')
