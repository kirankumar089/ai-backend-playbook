"""Reference solution, m16/fastapi-llm exercise: map a persistent 500 to HTTP 503, not 504.

The exercise: the ask_service maps timeouts to 504 and bad requests to 400. A THIRD case matters
in production: the model endpoint answers 500 and keeps doing it. 504 says "we never heard back in
time"; 503 says "the upstream is unavailable, try later" (RFC 9110) -- the right signal when the
failure is the upstream's own, and the one a load balancer understands. The SDK does not retry 4xx,
so the route must decide. We inject one 500 and verify the route answers 503 with no retry.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/m16 for apps

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from offline_llm.server import FakeServer

MODEL = "fake-ticket-assistant"


def inject_500_once(server) -> dict:
    cls = server.httpd.RequestHandlerClass
    original = cls._anthropic
    state = {"count": 0}

    def injected(self, body):
        state["count"] += 1
        if state["count"] == 1:
            data = json.dumps({"type": "error", "error": {"type": "api_error", "message": "local 500 test"}}).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return None
        return original(self, body)

    setattr(cls, "_anthropic", injected)
    return state


def build(base_url: str) -> FastAPI:
    app = FastAPI()
    app.state.client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0)

    @app.post("/ask")
    async def ask(body: dict) -> dict:
        try:
            reply = await app.state.client.messages.create(
                model=MODEL, max_tokens=50,
                messages=[{"role": "user", "content": body["text"]}])
        except anthropic.InternalServerError as exc:
            # Upstream says it is broken: not the caller's fault, not a timeout. 503, no retry:
            # an immediate retry of an overloaded endpoint usually makes the overload worse.
            raise HTTPException(status_code=503, detail=f"model endpoint failing (HTTP {exc.status_code})")
        text = "".join(b.text for b in reply.content if b.type == "text")
        return {"text": text}

    return app


def main() -> None:
    with FakeServer() as server:
        state = inject_500_once(server)
        app = build(server.url)
        with TestClient(app) as client:
            r = client.post("/ask", json={"text": "This ticket looks urgent."})
            print("first call :", r.status_code, r.json()["detail"], f"(endpoint attempts: {state['count']}, no retry)")
            r = client.post("/ask", json={"text": "This ticket looks urgent."})
            print("second call:", r.status_code, r.json()["text"], "(endpoint healthy again)")


if __name__ == "__main__":
    main()
