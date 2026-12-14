"""An exact-match cache in front of the model: hits never reach the endpoint (provable).

Lesson m16/caching-rate-limits. The service is examples/m16/apps/cache_service.py. The cache key
is a SHA-256 over a canonical JSON encoding of the request, so object key ORDER cannot split
entries. The proof a hit skipped the model is the stand-in server's own request log: its length
does not grow on a cache hit. Deterministic: fixed texts, fixed counts, generous rate bucket so
the limiter never fires here (the next script studies the limiter alone).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.server import REQUEST_LOG, FakeServer

from apps.cache_service import TokenBucket, canonical_key, create_app


class FakeClock:
    """A clock the script moves by hand: the bucket's refill math becomes deterministic."""

    def __init__(self) -> None:
        self.now_value = 0.0

    def __call__(self) -> float:
        return self.now_value


def main() -> None:
    # The canonical key is order-independent by construction; check it once at unit level.
    a = {"model": "m", "system": "s", "messages": [{"role": "user", "content": "x"}]}
    b = {"messages": a["messages"], "system": a["system"], "model": a["model"]}
    print("same request, two key orders -> same hash:", canonical_key(a) == canonical_key(b))
    changed = {**a, "system": "different system"}
    print("system prompt changed         -> new hash:", canonical_key(a) != canonical_key(changed))

    clock = FakeClock()
    bucket = TokenBucket(capacity=100, refill_per_second=1.0, now=clock)   # never fires in this script
    with FakeServer() as server:
        with TestClient(create_app(server.url, bucket)) as client:
            print()
            print("server request log starts at:", len(REQUEST_LOG))

            r1 = client.post("/ask", json={"text": "This ticket looks urgent.", "client_id": "client-1"}).json()
            print("ask 1 (client-1): cache_hit:", r1["cache_hit"], "reply:", repr(r1["text"]),
                  "| server log:", len(REQUEST_LOG))

            r2 = client.post("/ask", json={"text": "This ticket looks urgent.", "client_id": "client-2"}).json()
            print("ask 2 (client-2): cache_hit:", r2["cache_hit"], "| server log STILL:", len(REQUEST_LOG),
                  "(no model call was made)")

            r3 = client.post("/ask", json={"text": "How do I reset my password?", "client_id": "client-1"}).json()
            print("ask 3 (new text): cache_hit:", r3["cache_hit"], "| server log:", len(REQUEST_LOG))

            print()
            print("the cache key contains the request, not the caller: two callers, one entry.")
            print("whether that is RIGHT is a product decision (per-tenant isolation vs token savings).")


if __name__ == "__main__":
    main()
