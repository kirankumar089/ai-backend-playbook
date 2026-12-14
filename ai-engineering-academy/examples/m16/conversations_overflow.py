"""What happens when history grows past the context limit: a real 400, then the window fix.

Lesson m16/conversations-context. Two calls to the SAME stand-in endpoint (its context limit is
set to 300 stand-in tokens for this demo):
  1. a long conversation sent as-is -> the endpoint rejects it: anthropic.BadRequestError,
     "prompt is N tokens, over the 300 limit" (the stand-in enforces its limit exactly the
     way a real provider enforces a context window);
  2. the same conversation after fit_window() drops oldest turns -> accepted.
fit_window comes from examples/m16/apps/history_service.py. Deterministic: fixed texts, fixed
token counts.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))            # examples/m16 for apps

import anthropic
from apps.history_service import SYSTEM, fit_window, history_tokens
from offline_llm.scenarios import ticket_assistant
from offline_llm.server import FakeServer

MODEL = "fake-ticket-assistant"
SERVER_LIMIT = 300        # the stand-in endpoint enforces this context limit, like a provider's window


def build_long_history() -> list[dict]:
    """Twenty prior turns: enough to blow past the endpoint's limit without any padding tricks."""
    messages: list[dict] = []
    for i in range(15):
        messages.append({"role": "user", "content": f"help, my login page is slow every morning, this is report number {i}"})
        messages.append({"role": "assistant", "content": "This ticket looks urgent."})
    messages.append({"role": "user", "content": "help, the checkout page is down for me right now"})
    return messages


async def main() -> None:
    with FakeServer(model=ticket_assistant(max_context_tokens=SERVER_LIMIT)) as server:
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        messages = build_long_history()
        print("endpoint context limit:", SERVER_LIMIT, "stand-in tokens (the stand-in's, not any provider's)")
        print("history before trimming:", len(messages), "messages,", history_tokens(SYSTEM, messages), "stand-in tokens")

        try:
            await client.messages.create(model=MODEL, max_tokens=50, system=SYSTEM, messages=messages)
        except anthropic.BadRequestError as exc:
            print("untrimmed call      ->", type(exc).__name__, f"(HTTP {exc.status_code}): {exc.message}")

        kept, dropped = fit_window(SYSTEM, messages, budget=100)
        print(f"fit_window(100)     -> kept {len(kept)} messages, dropped {dropped} oldest, "
              f"{history_tokens(SYSTEM, kept)} stand-in tokens")
        reply = await client.messages.create(model=MODEL, max_tokens=50, system=SYSTEM, messages=kept)
        print("trimmed call        ->", "accepted, stop_reason", reply.stop_reason,
              "input_tokens", reply.usage.input_tokens)
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
