"""Watch a conversation grow turn by turn, and what the token-budget window does about it.

Lesson m16/conversations-context and Meridian stage 10. The service is examples/m16/apps/
history_service.py: every turn is sent to FakeServer through the real anthropic.AsyncAnthropic
client, together with whatever history survived the budget. The user turns below all match the
stand-in's 'urgent/help' rule, so every scripted reply is the same sentence: what changes is the
HISTORY around it. Counts are deterministic; the token counter is the stand-in's crude one.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

from fastapi.testclient import TestClient
from offline_llm.server import FakeServer

from apps.history_service import SYSTEM, create_app, history_tokens

USER_TURNS = [
    "help, my login page is slow every morning",
    "help, the checkout page is down for me",
    "help, I cannot upload files any more",
    "help, the dashboard shows an outage",
    "help, my password reset email never arrives",
]


def main() -> None:
    with FakeServer() as server:
        app = create_app(server.url, max_history_tokens=40)
        with TestClient(app) as client:
            print("budget: 40 stand-in tokens for system prompt + whole history")
            print("turn | unbounded_tokens | budgeted_tokens | kept messages | dropped pairs | reply input")
            unbounded: list[dict] = []
            for i, text in enumerate(USER_TURNS, 1):
                unbounded.append({"role": "user", "content": text})
                unbounded_count = history_tokens(SYSTEM, unbounded)
                r = client.post("/conversations/c-1/turns", json={"text": text})
                body = r.json()
                print(f"{i:>4} | {unbounded_count:>16} | {body['history_tokens']:>14} | "
                      f"{body['messages_kept']:>13} | {body['turns_dropped']:>12} | {body['input_tokens']}")
                unbounded.append({"role": "assistant", "content": body["reply"]})
            history = client.get("/conversations/c-1").json()["messages"]
            print("history now holds", len(history), "messages (the window kept it bounded)")
            print("note: the newest turn is never dropped, even when it alone is long")


if __name__ == "__main__":
    main()
