"""A FastAPI service that holds multi-turn conversation history under a token budget.

Lesson m16/conversations-context and Meridian stage 10. The conversation store is a plain dict
(a production service uses a database -- that swap is listed as "Not run here"). The model call
ends at examples/offline_llm FakeServer through the real anthropic.AsyncAnthropic client, and the
token counter is the stand-in's crude word-piece counter, used only so the budget and the stand-in
server's own 2000-token limit agree. No real provider is contacted.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

import anthropic
from fastapi import FastAPI, HTTPException
from offline_llm.fakechat import count_tokens
from pydantic import BaseModel

MODEL = "fake-ticket-assistant"
SYSTEM = "You are a concise support assistant."


class TurnIn(BaseModel):
    text: str


class TurnOut(BaseModel):
    reply: str
    input_tokens: int
    output_tokens: int
    messages_kept: int
    turns_dropped: int
    history_tokens: int


def history_tokens(system: str, messages: list[dict]) -> int:
    """Tokens the stand-in server will charge for this history (same counter it enforces)."""
    return count_tokens(system) + sum(count_tokens(str(m["content"])) for m in messages)


def fit_window(system: str, messages: list[dict], budget: int) -> tuple[list[dict], int]:
    """Drop the OLDEST turns until the history fits the budget; keep the newest user turn.

    Returns (kept_messages, turns_dropped). If even the newest user turn alone busts the budget
    there is nothing safe to drop, so the caller must refuse rather than silently truncate the
    user's current request.
    """
    kept = list(messages)
    dropped = 0
    # The stored history is alternating user/assistant messages. Remove a complete old
    # pair so the remaining context never starts with an orphaned assistant answer.
    while history_tokens(system, kept) > budget and len(kept) > 1:
        if len(kept) >= 3 and kept[0]["role"] == "user" and kept[1]["role"] == "assistant":
            kept = kept[2:]
            dropped += 1
        else:
            break
    return kept, dropped


def create_app(base_url: str, max_history_tokens: int = 80) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.client = anthropic.AsyncAnthropic(
            api_key="offline-placeholder", base_url=base_url, max_retries=0, timeout=5.0,
        )
        app.state.conversations: dict[str, list[dict]] = {}
        yield
        await app.state.client.close()

    app = FastAPI(title="history-service", lifespan=lifespan)

    @app.post("/conversations/{cid}/turns", response_model=TurnOut)
    async def turn(cid: str, body: TurnIn) -> TurnOut:
        history = app.state.conversations.setdefault(cid, [])
        candidate = history + [{"role": "user", "content": body.text}]
        kept, dropped = fit_window(SYSTEM, candidate, max_history_tokens)
        if history_tokens(SYSTEM, kept) > max_history_tokens:
            raise HTTPException(status_code=413, detail="single turn exceeds the history budget")
        reply = await app.state.client.messages.create(
            model=MODEL, max_tokens=100, system=SYSTEM, messages=kept,
        )
        answer = "".join(b.text for b in reply.content if b.type == "text")
        history[:] = kept + [{"role": "assistant", "content": answer}]
        return TurnOut(
            reply=answer, input_tokens=reply.usage.input_tokens, output_tokens=reply.usage.output_tokens,
            messages_kept=len(kept), turns_dropped=dropped,
            history_tokens=history_tokens(SYSTEM, kept),
        )

    @app.get("/conversations/{cid}")
    async def get_history(cid: str) -> dict:
        return {"conversation": cid, "messages": app.state.conversations.get(cid, [])}

    return app
