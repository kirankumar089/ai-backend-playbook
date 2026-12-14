"""Reference solution, m16/streaming exercise: make the SSE stream resumable with Last-Event-ID.

The exercise: SSE has built-in reconnect: the browser remembers the last event id it saw and sends
it back as the Last-Event-ID header. Make the route replay pieces after that id, so a reader that
drops mid-answer can pick up where it stopped. The stand-in can replay deterministically (its reply
is cached in app.state); a REAL model cannot resume a cancelled generation -- reconnect semantics
are a protocol skill, resuming generation is a model property you do not get for free.
All offline and deterministic.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # examples/ for offline_llm

from fastapi import FastAPI, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from fastapi.testclient import TestClient
from offline_llm.server import FakeServer

import anthropic

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."


def build(base_url: str) -> FastAPI:
    app = FastAPI()
    app.state.client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0)
    app.state.streams: dict[str, list[str]] = {}     # stream id -> its pieces (stand-in's replayable memory)

    @app.post("/chat/resumable", response_class=EventSourceResponse)
    async def resumable(body: dict, request: Request):
        stream_id = body.get("stream_id", "s-1")
        last_id = request.headers.get("last-event-id")

        if stream_id not in app.state.streams:                     # first visit: generate and remember
            reply = await app.state.client.messages.create(
                model=MODEL, max_tokens=50, system=SYSTEM, messages=[{"role": "user", "content": body["text"]}])
            text = "".join(b.text for b in reply.content if b.type == "text")
            app.state.streams[stream_id] = text.split(" ")

        pieces = app.state.streams[stream_id]
        start = int(last_id) + 1 if last_id is not None and last_id.isdigit() else 0
        for i in range(start, len(pieces)):
            yield ServerSentEvent(raw_data=json.dumps({"i": i, "text": pieces[i] + " "}),
                                   event="piece", id=str(i))
        yield ServerSentEvent(raw_data=json.dumps({"total": len(pieces)}), event="done", id="done")

    return app


def read_some(client, stream_id: str, last_event_id: str | None, stop_after: int | None = None):
    headers = {"Last-Event-ID": last_event_id} if last_event_id is not None else {}
    got = []
    with client.stream("POST", "/chat/resumable", json={"text": "This ticket looks urgent.", "stream_id": stream_id},
                       headers=headers) as response:
        for line in response.iter_lines():
            if line.startswith("data: ") and '"i"' in line:
                got.append(line)
                if stop_after is not None and len(got) == stop_after:
                    break
    return got


def main() -> None:
    with FakeServer() as server:
        app = build(server.url)
        with TestClient(app) as client:
            first = read_some(client, "s-1", None, stop_after=2)
            print("first connection   : read", len(first), "pieces, then the reader dropped:")
            for line in first:
                print("   ", line)
            print("   last id seen: 1")
            resumed = read_some(client, "s-1", "1")
            print("reconnected with Last-Event-ID: 1, received the REST of the answer:")
            for line in resumed:
                print("   ", line)
            print("the browser sends that header automatically on EventSource reconnect;")
            print("the SERVER decides what replaying means -- here, from the stand-in's cached pieces.")


if __name__ == "__main__":
    main()
