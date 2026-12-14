from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastapi.testclient import TestClient
from apps.errors_api import create_app

with tempfile.TemporaryDirectory() as folder:
    client = TestClient(create_app(Path(folder) / 'db.sqlite', now=1_900_000_000, knobs={'model_slow': True}))
    r = client.post('/ask', json={'question': 'refund deadline?'})
    assert r.status_code == 504
    assert r.headers['x-request-id'] == r.json()['error']['request_id']
print('deadline maps to 504 and keeps the request id')
