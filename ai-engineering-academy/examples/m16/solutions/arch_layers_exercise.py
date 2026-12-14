"""Reference solution, m16/architecture exercise: add a policy layer BEFORE the model call.

The exercise: extend the layered service (arch_shapes.py) with a sixth responsibility -- a
policy layer that refuses messages containing a card-like number -- and PROVE with the stand-in
server's request log that a refused message never becomes a model call. All offline, deterministic.
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # examples/ for offline_llm

import anthropic
from offline_llm.server import REQUEST_LOG, FakeServer

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."
CARD = re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b")


def policy_layer(text: str) -> tuple[bool, str]:
    """Refuse before the model ever sees the text: cheaper than a refusal after the call."""
    if CARD.search(text):
        return False, "card numbers are not accepted in chat"
    return True, ""


async def main() -> None:
    with FakeServer() as server:
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        for text in ["This ticket looks urgent.", "My card 4111 1111 1111 1111 was charged twice."]:
            allowed, reason = policy_layer(text)
            if not allowed:
                print("policy refused :", repr(text[:40]), "->", reason)
                continue
            reply = await client.messages.create(model=MODEL, max_tokens=50, system=SYSTEM,
                                                 messages=[{"role": "user", "content": text}])
            print("policy allowed :", repr(text[:40]), "-> model replied, input_tokens", reply.usage.input_tokens)
        print("model endpoint saw", len(REQUEST_LOG), "request(s): the refused message never arrived")
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
