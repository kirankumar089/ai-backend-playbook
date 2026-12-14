"""Read the exact SSE wire bytes a FastAPI streaming route sends, then parse them like a client.

Lesson m16/streaming. The route is examples/m16/apps/chat_sse.py; the pieces come from FakeServer
through the real anthropic.AsyncAnthropic streaming client. Output is deterministic: the scripted
reply has a fixed number of pieces, and no timings are printed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.server import FakeServer

from apps.chat_sse import create_app


def main() -> None:
    with FakeServer() as server:
        with TestClient(create_app(server.url)) as client:
            with client.stream("POST", "/chat/stream", json={"text": "This ticket looks urgent."}) as response:
                print("status:", response.status_code, "content-type:", response.headers["content-type"])
                print("--- exactly these bytes travel on the wire (blank line ends each event) ---")
                pieces, usage = [], None
                for line in response.iter_lines():
                    print(repr(line))
                    if line.startswith("data: "):
                        payload = json.loads(line[len("data: "):])
                        if isinstance(payload, dict) and "index" in payload:
                            pieces.append(payload["text"])
                        elif isinstance(payload, dict) and "input_tokens" in payload:
                            usage = payload
            print("--- what a client assembles from that wire ---")
            print("answer:", repr("".join(pieces)))
            print("usage :", json.dumps(usage, sort_keys=True))


if __name__ == "__main__":
    main()
