"""Walk ONE user question through the five responsibilities of an AI backend, with a real stand-in model call.

Lesson m16/architecture. Everything runs offline: the 'model' is examples/offline_llm FakeServer
(scripted FakeChat behind the real Anthropic client shape). The trace below is deterministic: no
timings are printed, only counts the stand-in computes.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/ for offline_llm

import anthropic
from offline_llm.server import FakeServer

SYSTEM = "You are a concise support assistant."
MODEL = "fake-ticket-assistant"


async def protocol_boundary(raw_body: bytes):
    """Layer 1: the service's own contract, independent of any model."""
    body = json.loads(raw_body)
    if not isinstance(body.get("text"), str) or not body["text"].strip():
        raise ValueError("text must be a non-empty string")
    return {"text": body["text"].strip()}


def context_assembly(system: str, history: list[dict], user_text: str) -> list[dict]:
    """Layer 2: what the model actually receives. History is state THIS service owns."""
    return history + [{"role": "user", "content": user_text}]


async def model_call(client, system: str, messages: list[dict]) -> tuple[str, dict]:
    """Layer 3: the one call that is slow, non-deterministic and billed in real systems."""
    reply = await client.messages.create(model=MODEL, max_tokens=100, system=system, messages=messages)
    text = "".join(b.text for b in reply.content if b.type == "text")
    return text, {"input_tokens": reply.usage.input_tokens, "output_tokens": reply.usage.output_tokens}


def output_validation(reply_text: str) -> dict:
    """Layer 4: shape checks only. Unlike a CRUD row, we cannot mechanically prove the text is CORRECT."""
    return {"non_empty": bool(reply_text.strip()), "length_chars": len(reply_text)}


def cost_and_log(user_text: str, reply_text: str, usage: dict) -> dict:
    """Layer 5: accounting and a secret-safe, content-free log line."""
    record = {
        "event": "turn_complete",
        "request_bytes": len(user_text.encode("utf-8")),
        "response_bytes": len(reply_text.encode("utf-8")),
        **usage,   # stand-in token counts, not a real provider's
    }
    return record


async def main() -> None:
    with FakeServer() as server:
        client = anthropic.AsyncAnthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        try:
            history: list[dict] = [
                {"role": "user", "content": "Earlier: my login page is slow in the morning."},
                {"role": "assistant", "content": "Earlier: I noted the morning slowdown."},
            ]
            body = await protocol_boundary(b'{"text":  "  This ticket looks urgent.  "}')
            print("layer 1 protocol boundary   : accepted text:", repr(body["text"]))
            messages = context_assembly(SYSTEM, history, body["text"])
            print("layer 2 context assembly    : messages sent:", len(messages), "(2 history + 1 new)")
            reply, usage = await model_call(client, SYSTEM, messages)
            print("layer 3 model call          : reply:", repr(reply))
            print("layer 3 model call          : stand-in usage:", json.dumps(usage, sort_keys=True))
            checks = output_validation(reply)
            print("layer 4 output validation   :", json.dumps(checks, sort_keys=True))
            record = cost_and_log(body["text"], reply, usage)
            print("layer 5 cost and log        :", json.dumps(record, sort_keys=True))
        finally:
            await client.close()


if __name__ == "__main__":
    asyncio.run(main())
