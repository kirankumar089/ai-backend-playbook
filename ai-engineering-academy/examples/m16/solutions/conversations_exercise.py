"""Reference solution, m16/conversations-context exercise: summarize dropped turns instead of
losing them silently.

The exercise: fit_window() (apps/history_service.py) drops the oldest turns outright. Extend it so
the dropped turns are REPLACED by one summary message (here a hand-written stand-in summary; in a
real system the model writes it during idle time). Requirements: the summary must fit the budget
together with the newest turn, the newest turn is never dropped, and the totals must prove it.
Deterministic: fixed texts, the stand-in's token counter.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # examples/ for offline_llm
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/m16 for apps

import anthropic
from apps.history_service import SYSTEM, history_tokens
from offline_llm.server import FakeServer

MODEL = "fake-ticket-assistant"


def summarize_and_fit(system: str, messages: list[dict], budget: int, summary: str) -> tuple[list[dict], int]:
    """Replace dropped turns with one summary message, until everything fits `budget`."""
    kept = list(messages)
    dropped = 0
    while history_tokens(system, kept) > budget and len(kept) > 1:
        kept.pop(0)
        dropped += 1
    if dropped:
        kept.insert(0, {"role": "user", "content": summary})
        # The summary itself costs tokens: trim again if it pushed us over.
        while history_tokens(system, kept) > budget and len(kept) > 2:
            kept.pop(1)
            dropped += 1
    if history_tokens(system, kept) > budget:
        raise ValueError("summary plus newest turn still exceeds the budget")
    return kept, dropped


async def main() -> None:
    messages = []
    for i in range(8):
        messages.append({"role": "user", "content": f"help, my login page is slow every morning, report {i}"})
        messages.append({"role": "assistant", "content": "This ticket looks urgent."})
    messages.append({"role": "user", "content": "help, the checkout page is down for me right now"})
    summary = "Summary: the user reported slow logins eight times; each was noted as urgent."

    print("history:", len(messages), "messages,", history_tokens(SYSTEM, messages), "stand-in tokens; budget 40")
    kept, dropped = summarize_and_fit(SYSTEM, messages, budget=40, summary=summary)
    print("after summarize_and_fit:", len(kept), "messages,", history_tokens(SYSTEM, kept),
          "stand-in tokens (dropped", dropped, "old turns, kept one summary + newest turn)")
    print("first message is now:", repr(kept[0]["content"]))
    print("newest turn preserved:", kept[-1]["content"] == messages[-1]["content"])

    with FakeServer() as server:
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        reply = await client.messages.create(model=MODEL, max_tokens=50, system=SYSTEM, messages=kept)
        print("endpoint accepted the summarized history: stop_reason", reply.stop_reason,
              "input_tokens", reply.usage.input_tokens)
        await client.close()
    print("a real system summarizes with the MODEL during idle turns; the stand-in summary is hand-written.")


if __name__ == "__main__":
    asyncio.run(main())
