from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastapi.testclient import TestClient
from apps.errors_api import create_app

with tempfile.TemporaryDirectory() as folder:
    app = create_app(Path(folder) / 'db.sqlite', now=1_900_000_000, knobs={'model_slow': True})
    response = TestClient(app).post('/ask', json={'question': 'What is the refund deadline?'})
    assert response.status_code == 504
    assert response.headers['x-request-id'] == response.json()['error']['request_id']
    assert response.json()['error']['retryable'] is True
print('deadline error: 504, matching request id, retryable')
