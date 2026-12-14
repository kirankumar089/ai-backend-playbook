"""A token-bucket rate limiter with an injected clock: deterministic, testable, no real sleeping.

Lesson m16/caching-rate-limits. The limiter is TokenBucket in examples/m16/apps/cache_service.py.
The script moves time by hand, so every allow/deny below is exactly reproducible -- the property
that makes rate-limit logic testable without waiting real seconds. HTTP semantics used: 429 for
"too many requests", plus a Retry-After header (RFC 9110 section 10.2.3) that says how long the
caller ought to wait. Deterministic output; the model endpoint is FakeServer.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.server import FakeServer

from apps.cache_service import TokenBucket, create_app


class FakeClock:
    def __init__(self) -> None:
        self.now_value = 0.0

    def __call__(self) -> float:
        return self.now_value


def main() -> None:
    # 1. Unit-level trace: capacity 2, refill 1 token/s, time moved by hand.
    clock = FakeClock()
    bucket = TokenBucket(capacity=2, refill_per_second=1.0, now=clock)
    print("bucket: capacity 2, refills 1 token per second, clock moved by hand")
    for t in (0.0, 0.1, 0.2, 0.6, 1.5, 1.6, 1.7):
        clock.now_value = t
        allowed, retry_after = bucket.try_take()
        outcome = f"allowed (wait was {retry_after:.2f}s)" if allowed else f"DENIED, retry after {retry_after:.2f}s"
        print(f"  t={t:>4.1f}s  ->  {outcome}")
    print("burst of 2, then denials until a token refills; steady rate becomes 1/s")

    # 2. The same bucket as an HTTP guard: 429 + Retry-After header.
    clock.now_value = 0.0
    bucket = TokenBucket(capacity=2, refill_per_second=1.0, now=clock)
    with FakeServer() as server:
        with TestClient(create_app(server.url, bucket)) as client:
            print()
            print("through the service, with the clock still under our control:")
            for t, text in [(0.0, "This ticket looks urgent."), (0.1, "This ticket looks urgent."),
                            (0.2, "This ticket looks urgent."), (1.5, "This ticket looks urgent.")]:
                clock.now_value = t
                r = client.post("/ask", json={"text": text, "client_id": "client-1"})
                retry_after = r.headers.get("retry-after", "-")
                print(f"  t={t:>4.1f}s -> HTTP {r.status_code}  Retry-After: {retry_after}"
                      + ("" if r.status_code == 429 else "  (model called)"))
            print("a denied request never reaches the model: being limited is free")


if __name__ == "__main__":
    main()
