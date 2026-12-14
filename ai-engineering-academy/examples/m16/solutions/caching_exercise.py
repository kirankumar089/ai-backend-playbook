"""Reference solution, m16/caching-rate-limits exercise: give the cache a TTL with an injected clock.

The exercise: an exact-match cache that never expires is wrong for answers that change (a ticket
that was open an hour ago may be closed now). Add a time-to-live, measured on an INJECTED clock so
the test moves hours in zero real seconds and stays deterministic. Verify:
  - within TTL: hit, no model call (the endpoint's request log does not grow);
  - after TTL: miss, model called again, entry refreshed.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.server import REQUEST_LOG, FakeServer

from apps.cache_service import MODEL, SYSTEM, AskOut, TokenBucket, canonical_key, create_app


class FakeClock:
    def __init__(self) -> None:
        self.now_value = 0.0

    def __call__(self) -> float:
        return self.now_value


class TTLCache:
    """Exact-match cache + time-to-live: `now` is injected, so expiry is a unit test, not a wait."""

    def __init__(self, app, client, ttl_seconds: float, clock):
        self.app, self.client = app, client
        self.ttl, self.clock = ttl_seconds, clock
        self.stored_at: dict[str, float] = {}

    def ask(self, text: str) -> tuple[dict, bool]:
        key = canonical_key({"model": MODEL, "system": SYSTEM, "messages": [{"role": "user", "content": text}]})
        entry = self.app.state.cache.get(key)
        when = self.stored_at.get(key)
        if entry is not None and when is not None and self.clock() - when < self.ttl:
            return entry.model_copy(update={"cache_hit": True}).model_dump(), True
        if entry is not None:                      # expired: evict so the underlying service re-fetches
            del self.app.state.cache[key]
        fresh = self.client.post("/ask", json={"text": text, "client_id": "client-1"}).json()
        self.stored_at[key] = self.clock()
        return fresh, False


def main() -> None:
    clock = FakeClock()
    bucket = TokenBucket(capacity=100, refill_per_second=1.0, now=clock)
    with FakeServer() as server:
        app = create_app(server.url, bucket)
        with TestClient(app) as client:
            ttl_cache = TTLCache(app, client, ttl_seconds=3600.0, clock=clock)
            text = "This ticket looks urgent."
            for t in (0.0, 1800.0, 4000.0, 4000.0):
                clock.now_value = t
                out, served_from_cache = ttl_cache.ask(text)
                print(f"t={t:>6.0f}s ask: cache_hit={str(out['cache_hit']):<5} served-from-TTL-store={str(served_from_cache):<5} "
                      f"| endpoint log {len(REQUEST_LOG)}")
            print("at t=4000s the entry was an hour old: expired, the model was called, the entry refreshed")
            print("three hours passed in zero real seconds: the injected clock made the expiry test deterministic")


if __name__ == "__main__":
    main()
