"""A FastAPI service that caches model answers and rate-limits callers with a token bucket.

Lesson m16/caching-rate-limits. Two concerns live side by side:
  * an EXACT-MATCH cache keyed by a canonical hash of the request, so cache hits never reach the
    model endpoint at all (provable from the stand-in server's request log);
  * a token-bucket rate limiter with an INJECTED clock, so its behaviour is deterministic and
    testable -- no real sleeping, no wall-clock dependence in tests.
A semantic (embedding-similarity) cache is deliberately NOT in this module: it can return a wrong
answer, so the lesson shows it separately with a small offline embedder instead of hiding it here.
No real provider is contacted; the model call ends at examples/offline_llm FakeServer through the
real anthropic.AsyncAnthropic client.
"""
from __future__ import annotations

import hashlib
import json
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import anthropic
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."


class AskIn(BaseModel):
    text: str
    client_id: str = "client-1"


class AskOut(BaseModel):
    text: str
    input_tokens: int
    output_tokens: int
    cache_hit: bool


def canonical_key(request: dict) -> str:
    """Hash a canonical encoding so object key ORDER cannot split cache entries.

    json.dumps with sort_keys makes {a:1,b:2} and {b:2,a:1} produce the same bytes, and the
    compact separator keeps the hash stable against formatting changes.
    """
    canonical = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass
class TokenBucket:
    """A refill-per-second bucket of `capacity` tokens; `now` is injected so tests are deterministic.

    One token admits one request; tokens refill continuously up to capacity. This is the classic
    limiter shape because it allows a small burst and then enforces an average rate.
    """
    capacity: float
    refill_per_second: float
    now: callable = time.monotonic
    tokens: float = field(default=0.0)
    last_refill: float = field(default=-1.0)

    def _refill(self) -> None:
        current = self.now()
        if self.last_refill < 0:
            self.tokens = self.capacity
        else:
            self.tokens = min(self.capacity, self.tokens + (current - self.last_refill) * self.refill_per_second)
        self.last_refill = current

    def try_take(self) -> tuple[bool, float]:
        """(allowed, retry_after_seconds). retry_after is the wait until one token has refilled."""
        self._refill()
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True, 0.0
        return False, (1.0 - self.tokens) / self.refill_per_second


def create_app(base_url: str, bucket: TokenBucket) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.client = anthropic.AsyncAnthropic(
            api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0,
        )
        app.state.cache: dict[str, AskOut] = {}
        yield
        await app.state.client.close()

    app = FastAPI(title="cache-service", lifespan=lifespan)

    @app.post("/ask", response_model=AskOut)
    async def ask(body: AskIn) -> AskOut:
        allowed, retry_after = bucket.try_take()
        if not allowed:
            # 429 with Retry-After tells a well-behaved caller exactly when to come back
            # (RFC 9110 section 10.2.3: Retry-After indicates how long the user agent ought to
            # wait). The header must travel ON the exception: headers set on the injected Response
            # object are discarded when an HTTPException aborts the request.
            seconds = max(1, int(round(retry_after + 0.5)))
            raise HTTPException(status_code=429, detail=f"rate limit exceeded, retry after {seconds}s",
                                headers={"Retry-After": str(seconds)})

        request = {"model": MODEL, "system": SYSTEM, "messages": [{"role": "user", "content": body.text}]}
        key = canonical_key(request)
        hit = app.state.cache.get(key)
        if hit is not None:
            return hit.model_copy(update={"cache_hit": True})

        reply = await app.state.client.messages.create(
            model=MODEL, max_tokens=100, system=SYSTEM,
            messages=[{"role": "user", "content": body.text}],
        )
        text = "".join(b.text for b in reply.content if b.type == "text")
        out = AskOut(text=text, input_tokens=reply.usage.input_tokens, output_tokens=reply.usage.output_tokens, cache_hit=False)
        app.state.cache[key] = out
        return out

    return app
