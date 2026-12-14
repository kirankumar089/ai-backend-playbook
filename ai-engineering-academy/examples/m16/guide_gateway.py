from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from offline_llm.server import FakeServer
from apps.ask_service import create_app

with FakeServer() as server:
    with TestClient(create_app(server.url)) as client:
        response = client.post('/ask', json={'text': 'This ticket looks urgent.'})
        assert response.status_code == 200
        assert response.json()['input_tokens'] > 0
        assert response.json()['text'] == 'This ticket looks urgent.'
print('gateway /ask: 200 with text and usage')
