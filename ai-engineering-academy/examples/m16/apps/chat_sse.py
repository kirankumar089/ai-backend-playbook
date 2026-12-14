"""A FastAPI app that streams model output as Server-Sent Events.

Lesson m16/streaming. The model call ends at examples/offline_llm FakeServer through the real
anthropic.AsyncAnthropic client (streaming form); the server route re-emits each piece as an SSE
event so a browser or httpx client sees the pieces one at a time instead of waiting for the whole
answer. No real provider is contacted.
"""
from __future__ import annotations

import json
from contextlib import asynccontextmanager

import anthropic
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."


class AskIn(BaseModel):
    text: str


async def sse_pieces(client: anthropic.AsyncAnthropic, text: str, outcomes: list | None = None):
    """The stream itself: one SSE event per model piece, then a final usage event.

    The ServerSentEvent fields below become the exact wire lines: event:, data:, id:, and a final
    comment line (a line starting with ':') that clients ignore and proxies keep alive with.
    `outcomes` (optional, used by the tests) records whether this generator ran to completion or
    was cancelled because the reader went away: the finally block runs either way, so the model
    stream is always closed.
    """
    completed = False
    try:
        async with client.messages.stream(
            model=MODEL, max_tokens=100, system=SYSTEM,
            messages=[{"role": "user", "content": text}],
        ) as stream:
            index = 0
            async for piece in stream.text_stream:
                yield ServerSentEvent(
                    raw_data=json.dumps({"index": index, "text": piece}),
                    event="piece", id=str(index),
                )
                index += 1
            final = await stream.get_final_message()
        yield ServerSentEvent(
            raw_data=json.dumps({"input_tokens": final.usage.input_tokens, "output_tokens": final.usage.output_tokens}),
            event="usage", id="usage",
        )
        yield ServerSentEvent(comment="stream complete")
        completed = True
    finally:
        if outcomes is not None:
            outcomes.append("complete" if completed else "cancelled")


def create_app(base_url: str) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.client = anthropic.AsyncAnthropic(
            api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0,
        )
        yield
        await app.state.client.close()

    app = FastAPI(title="chat-sse", lifespan=lifespan)
    app.state.outcomes: list[str] = []     # test instrumentation: completed or cancelled per stream

    @app.post("/chat/stream", response_class=EventSourceResponse)
    async def chat_stream(body: AskIn):
        """The route is a thin wrapper: FastAPI needs response_class=EventSourceResponse AND a
        generator body (yield, not return) for the response to stream."""
        async for event in sse_pieces(app.state.client, body.text, app.state.outcomes):
            yield event

    return app
