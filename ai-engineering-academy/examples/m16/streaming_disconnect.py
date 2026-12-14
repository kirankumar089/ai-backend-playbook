"""A reader that walks away mid-stream: the server cancels the generator, with a real socket.

Lesson m16/streaming. This script starts a REAL uvicorn server on 127.0.0.1 (free port, stopped
before the script exits) because the disconnect behaviour it demonstrates cannot be observed
through FastAPI's in-process test client: TestClient/ASGITransport never send the ASGI
http.disconnect message while a response is in flight, so with them the route generator is simply
abandoned. Under a real server the story is the one production cares about: the moment the
socket closes, the framework cancels the streaming route, the route's finally block runs, and the
model stream is closed instead of finishing a reply nobody will read.
"""
from __future__ import annotations

import asyncio
import json
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

import uvicorn
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent

MODEL = "fake-ticket-assistant"


def build_slow_app() -> FastAPI:
    """The same SSE shape as apps/chat_sse.py, but each piece costs 0.1s of real wait, like a
    model generating token by token. Outcomes are recorded so we can see cancel vs complete."""
    app = FastAPI()
    app.state.outcomes: list[tuple[str, float]] = []

    @app.post("/chat/slow", response_class=EventSourceResponse)
    async def chat_slow(body: dict):
        completed = False
        started = time.monotonic()
        try:
            pieces = ["This ", "ticket ", "looks ", "urgent.", " Another.", " Done."]
            for i, piece in enumerate(pieces):
                await asyncio.sleep(0.1)                 # stand-in for slow generation
                yield ServerSentEvent(raw_data=json.dumps({"i": i, "text": piece}), event="piece", id=str(i))
            completed = True
        finally:
            app.state.outcomes.append(("complete" if completed else "cancelled", time.monotonic() - started))

    return app


def read_pieces_then_close(port: int, want: int) -> float:
    """Open a raw HTTP socket, read `want` piece events, then close the socket hard."""
    started = time.monotonic()
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    body = json.dumps({"text": "x"}).encode()
    s.sendall(b"POST /chat/slow HTTP/1.1\r\nHost: t\r\nContent-Type: application/json\r\n"
              + f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    s.settimeout(5)
    data = b""
    while data.count(b"event: piece") < want:
        chunk = s.recv(4096)
        if not chunk:
            break
        data += chunk
    s.close()
    return time.monotonic() - started


def main() -> None:
    app = build_slow_app()
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="ERROR")
    uv_server = uvicorn.Server(config)
    thread = threading.Thread(target=uv_server.run, daemon=True)
    thread.start()
    while not uv_server.started:
        time.sleep(0.01)
    port = uv_server.servers[0].sockets[0].getsockname()[1]
    try:
        elapsed = read_pieces_then_close(port, want=2)
        print(f"reader saw 2 pieces after {elapsed:.2f}s, then closed the socket mid-stream")
        deadline = time.monotonic() + 2.0
        while len(app.state.outcomes) < 1 and time.monotonic() < deadline:
            time.sleep(0.01)
        outcome, gen_elapsed = app.state.outcomes[0]
        print(f"route generator outcome: {outcome} after {gen_elapsed:.2f}s (cancelled at once, not run to completion)")
    finally:
        uv_server.should_exit = True
        thread.join(timeout=3)
        print("uvicorn stopped before exit:", not thread.is_alive())


if __name__ == "__main__":
    main()
