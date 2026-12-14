"""A deadline on the model call, mapped to HTTP 504; typed SDK errors mapped to real statuses.

Lesson m16/fastapi-llm. The service is examples/m16/apps/ask_service.py. Three paths are driven:
  1. a normal call (200),
  2. an oversized prompt the stand-in endpoint rejects -> anthropic.BadRequestError -> HTTP 400,
  3. a slow model and a 0.05s deadline -> asyncio.timeout fires -> HTTP 504.
Seconds are printed as measured values.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))           # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.fakechat import FakeChat
from offline_llm.scenarios import ticket_assistant
from offline_llm.server import FakeServer

from apps.ask_service import create_app


class SlowChat(FakeChat):
    """Every call takes `delay` seconds, server-side, like a slow or overloaded model."""

    def __init__(self, delay: float, rules, max_context_tokens: int = 2000):
        super().__init__(name="fake-ticket-assistant", rules=rules, max_context_tokens=max_context_tokens)
        self.delay = delay

    def messages_create(self, **kwargs):
        time.sleep(self.delay)
        return super().messages_create(**kwargs)


def quiet_teardown(server) -> None:
    """A timed-out model call is cancelled mid-flight, so the stand-in's keep-alive thread later
    hits a connection reset; socketserver would print a traceback with the client's random port.
    That teardown noise is expected here; silencing it keeps captured output deterministic."""
    server.httpd.handle_error = lambda *args: None


def main() -> None:
    with FakeServer() as fast_server:
        quiet_teardown(fast_server)
        with TestClient(create_app(fast_server.url)) as client:
            started = time.monotonic()
            r = client.post("/ask", json={"text": "This ticket looks urgent."})
            print("normal call        :", r.status_code, r.json()["text"], f"(took {time.monotonic() - started:.3f}s)")

            r = client.post("/ask", json={"text": "help " * 3000, "timeout_seconds": 3.0})
            print("oversized prompt   :", r.status_code, r.json()["detail"][:40], "... (BadRequestError -> 400)")

    base = ticket_assistant()
    with FakeServer(model=SlowChat(0.2, base.rules, base.max_context_tokens)) as slow_server:
        quiet_teardown(slow_server)
        with TestClient(create_app(slow_server.url)) as client:
            started = time.monotonic()
            r = client.post("/ask", json={"text": "This ticket looks urgent.", "timeout_seconds": 0.05})
            print(f"deadline exceeded  : {r.status_code} {r.json()['detail'][:30]} ... (asyncio.timeout -> 504, took {time.monotonic() - started:.3f}s)")
            r = client.post("/ask", json={"text": "This ticket looks urgent.", "timeout_seconds": 1.0})
            print("deadline generous  :", r.status_code, r.json()["text"], "(0.2s call fits a 1.0s deadline)")


if __name__ == "__main__":
    main()
