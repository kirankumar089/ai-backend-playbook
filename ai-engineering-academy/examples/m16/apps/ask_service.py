"""FastAPI service around one model call: an async client, a request deadline, typed-error mapping.

Lesson m16/fastapi-llm. Every model call ends at examples/offline_llm FakeServer through the REAL
anthropic.AsyncAnthropic client (base_url pointed at the local server, dummy key). No real provider
is contacted anywhere in this module.
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

import anthropic
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."


class AskIn(BaseModel):
    text: str
    timeout_seconds: float = 3.0


class AskOut(BaseModel):
    text: str
    input_tokens: int
    output_tokens: int


async def ask_with_policy(client: anthropic.AsyncAnthropic, text: str, timeout_seconds: float) -> AskOut:
    """One model call under a deadline, with the SDK's typed errors mapped to HTTP statuses.

    asyncio.timeout cancels the awaited call when the deadline passes; the SDK's own read
    timeout raises APITimeoutError first if it is shorter. Both become HTTP 504, because the
    client of THIS service did nothing wrong and can safely retry (RFC 9110 describes 504 as the
    gateway not receiving a timely response from an upstream server). A 400 from the endpoint is
    different: the request itself was rejected, identical bytes cannot succeed, so the caller
    gets a 400 and no retry.
    """
    try:
        async with asyncio.timeout(timeout_seconds):
            reply = await client.messages.create(
                model=MODEL, max_tokens=100, system=SYSTEM,
                messages=[{"role": "user", "content": text}],
            )
    except TimeoutError:
        raise HTTPException(status_code=504, detail="model did not answer before the deadline")
    except anthropic.APITimeoutError:
        raise HTTPException(status_code=504, detail="model client timed out")
    except anthropic.BadRequestError:
        raise HTTPException(status_code=400, detail="model endpoint rejected the request")
    except anthropic.APIConnectionError:
        raise HTTPException(status_code=502, detail="model endpoint unreachable")
    text_out = "".join(b.text for b in reply.content if b.type == "text")
    return AskOut(text=text_out, input_tokens=reply.usage.input_tokens, output_tokens=reply.usage.output_tokens)


def create_app(base_url: str) -> FastAPI:
    """Build the app; the script that drives it owns the FakeServer and passes its URL here."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.client = anthropic.AsyncAnthropic(
            api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0,
        )
        yield
        await app.state.client.close()

    app = FastAPI(title="ask-service", lifespan=lifespan)

    @app.post("/ask", response_model=AskOut)
    async def ask(body: AskIn) -> AskOut:
        return await ask_with_policy(app.state.client, body.text, body.timeout_seconds)

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok", "client_ready": hasattr(app.state, "client")}

    return app
