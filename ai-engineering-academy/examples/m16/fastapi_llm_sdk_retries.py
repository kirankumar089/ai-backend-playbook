"""The SDK's built-in retries, measured: what is retried, what is not, what Retry-After does.

Lesson m16/fastapi-llm. The anthropic SDK (2.20.0, read from its installed source) retries 429,
408, 409, >=500 and connection failures, up to max_retries (default 2), waiting between attempts
with exponential backoff (0.5s doubling, capped at 8s) times a random 0.75-1.0 jitter, and it uses
a Retry-After response header FIRST when present. We observe that behaviour through FakeServer by
injecting failures into one server instance, never a real provider.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/ for offline_llm

import anthropic
from offline_llm.server import FakeServer

MODEL = "fake-ticket-assistant"
MESSAGES = [{"role": "user", "content": "This ticket looks urgent."}]


def inject_status(server, attempts: int, status: int, retry_after: str | None = None) -> dict:
    """Make this FakeServer instance answer the first `attempts` /v1/messages calls with `status`.

    When retry_after is given it is sent as a Retry-After response header, the way a real rate
    limiter tells a well-behaved client when to come back.
    """
    cls = server.httpd.RequestHandlerClass
    original = cls._anthropic
    state = {"count": 0}

    def injected(self, body):
        state["count"] += 1
        if state["count"] <= attempts:
            data = json.dumps({"type": "error", "error": {"type": "rate_limit_error", "message": "local retry test"}}).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            if retry_after is not None:
                self.send_header("Retry-After", retry_after)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return None
        return original(self, body)

    setattr(cls, "_anthropic", injected)
    return state


async def one_call(client) -> None:
    reply = await client.messages.create(model=MODEL, max_tokens=50, messages=MESSAGES)
    assert reply.stop_reason in ("end_turn", "tool_use")


async def main() -> None:
    with FakeServer() as server:
        # 1. Two injected 429s, max_retries=2: the SDK retries both and succeeds on attempt 3.
        state = inject_status(server, attempts=2, status=429)
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=2, timeout=5.0)
        started = time.monotonic()
        await one_call(client)
        print(f"429 twice, max_retries=2: attempts={state['count']} (1 + 2 retries), took {time.monotonic() - started:.2f}s")
        await client.close()

        # 2. Same failures but the response carries Retry-After: 0.1 -> the SDK waits ~0.1s, not the default ~0.5s+.
        state = inject_status(server, attempts=2, status=429, retry_after="0.1")
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=2, timeout=5.0)
        started = time.monotonic()
        await one_call(client)
        print(f"with Retry-After: 0.1  : attempts={state['count']}, took {time.monotonic() - started:.2f}s (header honoured over default backoff)")
        await client.close()

        # 3. max_retries=0: the same 429 surfaces immediately as a TYPED exception.
        state = inject_status(server, attempts=1, status=429)
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        try:
            await one_call(client)
        except anthropic.RateLimitError as exc:
            print(f"max_retries=0, 429      : raises {type(exc).__name__}, status_code={exc.status_code}, attempts={state['count']}")
        await client.close()

        # 4. A 500 with max_retries=0: typed APIStatusError, same immediate surface.
        state = inject_status(server, attempts=1, status=500)
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        try:
            await one_call(client)
        except anthropic.APIStatusError as exc:
            print(f"max_retries=0, 500      : raises {type(exc).__name__}, status_code={exc.status_code}, attempts={state['count']}")
        await client.close()

        # 5. A 400 is NOT retried: the endpoint rejected the request; identical bytes cannot succeed.
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=2, timeout=5.0)
        try:
            await client.messages.create(model=MODEL, max_tokens=50, messages=[{"role": "user", "content": "help " * 3000}])
        except anthropic.BadRequestError as exc:
            print(f"400 from oversized prompt: raises {type(exc).__name__}, status_code={exc.status_code} -- a retry cannot help")
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
