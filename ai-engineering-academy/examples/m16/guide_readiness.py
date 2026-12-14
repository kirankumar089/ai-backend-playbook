from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastapi.testclient import TestClient
from apps.errors_api import create_app

with tempfile.TemporaryDirectory() as folder:
    client = TestClient(create_app(Path(folder) / 'db.sqlite', now=1_900_000_000))
    assert client.get('/health').status_code == 200
    ready = client.get('/ready')
    assert ready.status_code == 200 and ready.json()['status'] == 'ready'
print('liveness and readiness both pass with indexed corpus and healthy stand-in')
