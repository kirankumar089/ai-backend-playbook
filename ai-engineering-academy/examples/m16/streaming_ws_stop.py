"""The stop button: two-way WebSocket chat, cancelled mid-stream, over TestClient.

Lesson m16/streaming. The route is examples/m16/apps/chat_ws.py. The client (a browser in real
life) receives pieces and can send "stop" WHILE pieces are still arriving -- the thing a
one-directional SSE stream cannot carry. What the CLIENT receives is deterministic (it chooses
when to stop); the server's piece pace uses short real sleeps.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.server import FakeServer

from apps.chat_ws import create_app


def quiet_teardown(server) -> None:
    """The stop button cancels a model request mid-flight, so the stand-in's keep-alive thread
    later hits a connection reset; socketserver would print a traceback with the client's random
    port to stderr. That teardown noise is expected here, and silencing it keeps the captured
    output deterministic. Real errors still surface as test failures."""
    server.httpd.handle_error = lambda *args: None


def main() -> None:
    with FakeServer() as server:
        quiet_teardown(server)
        with TestClient(create_app(server.url)) as client:
            # 1. A conversation that runs to the end.
            with client.websocket_connect("/ws/chat") as ws:
                ws.send_text(json.dumps({"text": "This ticket looks urgent."}))
                messages = []
                while True:
                    message = json.loads(ws.receive_text())
                    messages.append(message)
                    if message["type"] in ("done", "stopped"):
                        break
            pieces = [m["text"] for m in messages if m["type"] == "piece"]
            print("run to the end :", len(pieces), "pieces:", repr("".join(pieces)), "| final:", messages[-1]["type"])

            # 2. The same conversation, but the client presses stop after 2 pieces.
            with client.websocket_connect("/ws/chat") as ws:
                ws.send_text(json.dumps({"text": "This ticket looks urgent."}))
                received = 0
                stop_ack = None
                while True:
                    message = json.loads(ws.receive_text())
                    if message["type"] == "piece":
                        received += 1
                        if received == 2:
                            ws.send_text("stop")
                    elif message["type"] == "stopped":
                        stop_ack = message
                        break
                    elif message["type"] == "done":
                        stop_ack = None
                        break
            print("stop after 2    : client kept", received, "pieces; server acknowledged:", stop_ack["type"])


if __name__ == "__main__":
    main()
