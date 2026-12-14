"""A FastAPI app with a two-way WebSocket chat route: the client can press stop mid-stream.

Lesson m16/streaming. The pieces come from examples/offline_llm FakeServer through the real
anthropic.AsyncAnthropic streaming client; the WebSocket is the only part a plain HTTP response
cannot do: the SERVER streams pieces AND the CLIENT can send "stop" while pieces are still coming.
No real provider is contacted.
"""
from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager

import anthropic
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."


async def produce_pieces(client: anthropic.AsyncAnthropic, websocket: WebSocket, text: str,
                         pieces_sent: list[str]) -> None:
    """Stream model pieces to the socket until the answer ends (or the task is cancelled)."""
    async with client.messages.stream(
        model=MODEL, max_tokens=100, system=SYSTEM,
        messages=[{"role": "user", "content": text}],
    ) as stream:
        async for piece in stream.text_stream:
            pieces_sent.append(piece)
            await websocket.send_text(json.dumps({"type": "piece", "text": piece}))
            await asyncio.sleep(0.02)          # pacing so a client can stop mid-answer


async def listen_for_stop(websocket: WebSocket) -> None:
    """Listen on the SAME connection for the reader's messages; return when "stop" arrives."""
    while True:
        message = await websocket.receive_text()
        if message.strip().lower() == "stop":
            return


def create_app(base_url: str) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.client = anthropic.AsyncAnthropic(
            api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0,
        )
        yield
        await app.state.client.close()

    app = FastAPI(title="chat-ws", lifespan=lifespan)

    @app.websocket("/ws/chat")
    async def ws_chat(websocket: WebSocket):
        """Two tasks share one connection: a producer streaming pieces, a listener for "stop".

        This is what SSE cannot express: SSE is server-to-client only, so a stop message would
        need a second channel. Here both directions share the socket. Cancelling the producer
        raises CancelledError inside the model stream and the SDK's async context closes the HTTP
        response to the model endpoint -- the server stops paying for a departed reader.
        """
        await websocket.accept()
        start = json.loads(await websocket.receive_text())
        pieces_sent: list[str] = []
        producer = asyncio.create_task(produce_pieces(app.state.client, websocket, start.get("text", ""), pieces_sent))
        listener = asyncio.create_task(listen_for_stop(websocket))
        await asyncio.wait({producer, listener}, return_when=asyncio.FIRST_COMPLETED)
        if listener.done() and not producer.done():
            producer.cancel()
            try:
                await producer
            except asyncio.CancelledError:
                pass
            await websocket.send_text(json.dumps({"type": "stopped"}))
        else:
            await websocket.send_text(json.dumps({"type": "done", "pieces": len(pieces_sent)}))
            listener.cancel()
        await websocket.close()

    return app
