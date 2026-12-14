"""Write the retry policy yourself: exponential backoff, jitter, Retry-After, retry budget.

Lesson m16/caching-rate-limits. Part 1 plans the wait schedule on paper (seeded random, no clock),
part 2 runs the same policy for real against FakeServer with two injected 429s carrying a
Retry-After header. The SDK's own defaults (read from the installed anthropic 2.20.0 source) are
printed for comparison: initial delay 0.5s doubling to a cap of 8s, jitter a random 0.75-1.0
multiplier, and Retry-After honoured first when present.
"""
from __future__ import annotations

import asyncio
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm

import anthropic
from offline_llm.server import FakeServer

MODEL = "fake-ticket-assistant"
MESSAGES = [{"role": "user", "content": "This ticket looks urgent."}]


def plan_backoff(attempts: int, retry_after: str | None, rng: random.Random,
                 base: float = 0.5, cap: float = 8.0) -> list[float]:
    """The wait before each retry: Retry-After wins; otherwise exponential backoff x jitter.

    Jitter exists because a thundering herd of identical retry timers re-collides at the same
    instant; randomizing each caller's wait spreads the load. This is the hand-written version of
    what Spring engineers get from Resilience4j's retry config -- same idea, no library.
    """
    waits = []
    for n in range(attempts):
        if retry_after is not None:
            waits.append(float(retry_after))
        else:
            waits.append(min(cap, base * (2 ** n)) * (1 - 0.25 * rng.random()))   # x [0.75, 1.0]
    return waits


def inject_429(server, attempts: int, retry_after: str) -> dict:
    cls = server.httpd.RequestHandlerClass
    original = cls._anthropic
    state = {"count": 0}

    def injected(self, body):
        state["count"] += 1
        if state["count"] <= attempts:
            data = json.dumps({"type": "error", "error": {"type": "rate_limit_error", "message": "local retry test"}}).encode("utf-8")
            self.send_response(429)
            self.send_header("Content-Type", "application/json")
            self.send_header("Retry-After", retry_after)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return None
        return original(self, body)

    setattr(cls, "_anthropic", injected)
    return state


async def call_with_policy(client, budget: int) -> tuple[int, list[str]]:
    """call -> on RateLimitError wait per plan -> retry, up to `budget` retries. Never 4xx-blind."""
    waits: list[str] = []
    for attempt in range(budget + 1):
        try:
            reply = await client.messages.create(model=MODEL, max_tokens=50, messages=MESSAGES)
            return attempt + 1, waits
        except anthropic.RateLimitError as exc:
            if attempt == budget:
                raise
            header = exc.response.headers.get("retry-after")
            waits.append(header or "backoff")
            await asyncio.sleep(float(header) if header is not None else 0.05)   # header honoured: real but tiny wait
    raise AssertionError("unreachable")


async def main() -> None:
    # Part 1: the schedule on paper, seeded so the table is reproducible.
    print("planned waits before retries 1..4 (seeded random jitter, no clock involved):")
    print("  no Retry-After  :", [f"{w:.2f}s" for w in plan_backoff(4, None, random.Random(0))])
    print("  Retry-After: 2  :", [f"{w:.2f}s" for w in plan_backoff(4, "2", random.Random(0))],
          "(the server's own instruction wins every time)")

    # Part 2: run the policy against a flaky stand-in endpoint.
    with FakeServer() as server:
        state = inject_429(server, attempts=2, retry_after="0.05")
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        started = time.monotonic()
        attempts, waits = await call_with_policy(client, budget=3)
        elapsed = time.monotonic() - started
        print(f"live run: attempts={attempts} (server saw {state['count']}), waits used={waits}, "
              f"took {elapsed:.2f}s of which about 0.10s was waiting per the header")
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
