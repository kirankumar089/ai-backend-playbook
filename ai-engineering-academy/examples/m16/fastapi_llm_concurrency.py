"""Where blocking actually bites: three route shapes, n concurrent requests, one event loop.

Lesson m16/fastapi-llm. THE core demo. The stand-in model sleeps 0.2 s per call (server side), the
way a real model call takes seconds. All n requests share ONE event loop, the way one uvicorn
worker is one loop. The numbers below are measured seconds: they differ run to run, which is why
the lesson quotes them as 'about', never as exact constants.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/ for offline_llm

import anthropic
import httpx
from fastapi import FastAPI
from offline_llm.fakechat import FakeChat
from offline_llm.scenarios import ticket_assistant
from offline_llm.server import FakeServer

MODEL = "fake-ticket-assistant"
TEXT = "This ticket looks urgent."


class SlowChat(FakeChat):
    """A stand-in whose every call takes `delay` seconds, server-side, like a slow model."""

    def __init__(self, delay: float, rules, max_context_tokens: int = 2000):
        super().__init__(name="fake-ticket-assistant", rules=rules, max_context_tokens=max_context_tokens)
        self.delay = delay

    def messages_create(self, **kwargs):
        time.sleep(self.delay)          # real seconds, but only 0.2 and only a handful of calls
        return super().messages_create(**kwargs)


def build_demo_app(base_url: str) -> FastAPI:
    """Three routes, one app. The sync client object is thread-safe for separate calls."""
    sync_client = anthropic.Anthropic(api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0)
    async_client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0)
    app = FastAPI()
    app.state.close_these = (sync_client, async_client)

    @app.post("/blocking-in-async")
    async def blocking_in_async(body: dict) -> dict:
        # ANTI-PATTERN: a blocking SDK call inside an async route. While it waits, the whole
        # event loop waits with it. With n concurrent requests, they take turns: n x delay.
        reply = sync_client.messages.create(model=MODEL, max_tokens=50, messages=[{"role": "user", "content": body["text"]}])
        return {"reply": reply.content[0].text}

    @app.post("/sync-def-route")
    def sync_def_route(body: dict) -> dict:
        # A `def` (not async def) route: FastAPI runs it in the anyio worker threadpool
        # (default capacity 40), so blocking here does NOT block the event loop.
        reply = sync_client.messages.create(model=MODEL, max_tokens=50, messages=[{"role": "user", "content": body["text"]}])
        return {"reply": reply.content[0].text}

    @app.post("/async-await")
    async def async_await(body: dict) -> dict:
        # The fix: an async SDK client, awaited. The loop is free while the HTTP call is in flight.
        reply = await async_client.messages.create(model=MODEL, max_tokens=50, messages=[{"role": "user", "content": body["text"]}])
        return {"reply": reply.content[0].text}

    return app


async def drive_concurrent(app: FastAPI, path: str, n: int) -> float:
    """Fire n requests at once through ONE transport (one event loop, like one uvicorn worker).

    Tasks are started 0.01s apart: the stand-in HTTP server has a tiny accept backlog, so a burst
    of 8 brand-new connections at the same microsecond can be refused outright. The stagger is
    100x smaller than the 0.2s each call takes, so the requests still overlap -- which is what
    the measurement is about.
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        started = time.monotonic()
        tasks = []
        for _ in range(n):
            tasks.append(asyncio.create_task(client.post(path, json={"text": TEXT})))
            await asyncio.sleep(0.005)          # let this one connect before the next starts
        responses = await asyncio.gather(*tasks)
        elapsed = time.monotonic() - started
    assert all(r.status_code == 200 for r in responses), "a request failed"
    return elapsed


async def main() -> None:
    base = ticket_assistant()
    with FakeServer(model=SlowChat(0.2, base.rules, base.max_context_tokens)) as server:
        app = build_demo_app(server.url)
        print("stand-in model sleeps 0.2s per call; every number below is measured on this machine")
        for n in (2, 8):
            elapsed = await drive_concurrent(app, "/blocking-in-async", n)
            print(f"blocking call inside async def : n={n}  total {elapsed:.3f}s  (requests take turns)")
        elapsed = await drive_concurrent(app, "/sync-def-route", 8)
        print(f"blocking call in a plain def route: n=8  total {elapsed:.3f}s  (threadpool, loop free)")
        elapsed = await drive_concurrent(app, "/async-await", 8)
        print(f"awaited async client call         : n=8  total {elapsed:.3f}s  (calls overlap)")
        print("8 requests x 0.2s each: serialized would be about 1.6s, overlapped about 0.2s")
        await app.state.close_these[1].close()
        app.state.close_these[0].close()


if __name__ == "__main__":
    asyncio.run(main())
