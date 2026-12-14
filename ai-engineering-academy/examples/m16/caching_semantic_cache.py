"""A semantic cache: the similarity threshold decides between token savings and wrong answers.

Lesson m16/caching-rate-limits. The embedder is examples/offline_rag GloveAverageEmbedder -- a
REAL offline embedder but a bag of averaged word vectors (word order ignored, one vector per word,
70,000-word vocabulary), so its similarity scores are stand-in scores and must never be quoted as
any real model's. The scripted model here has two distinct rules (password, router), so a FALSE
cache hit is visible: the router question would receive the password answer.
Deterministic: fixed vectors, fixed thresholds.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # examples/ for offline_llm, offline_rag

from offline_llm.fakechat import FakeChat
from offline_llm.server import FakeServer
from offline_rag.embedders import GloveAverageEmbedder, cosine

RULES = [
    (r"password", lambda text, system, tools: ([{"type": "text", "text": "Use the forgot-password link to reset your password."}], "end_turn")),
    (r"router", lambda text, system, tools: ([{"type": "text", "text": "Hold the reset button for ten seconds to reset your router."}], "end_turn")),
    (r"username", lambda text, system, tools: ([{"type": "text", "text": "Usernames are changed in account settings."}], "end_turn")),
]
STORED_QUESTION = "how do i reset my password"
QUERIES = [
    ("how can i reset my password", "paraphrase of the stored question"),
    ("how do i reset my router", "different question, similar words"),
    ("how do i change my username", "different question, different words"),
]


def main() -> None:
    embedder = GloveAverageEmbedder()
    stored_vector = embedder.embed(STORED_QUESTION)
    stored_reply = "Use the forgot-password link to reset your password."

    print("stored question:", repr(STORED_QUESTION))
    print(f"{'query':<32} {'similarity':<10} at threshold 0.85 / at 0.90")
    for question, note in QUERIES:
        similarity = cosine(embedder.embed(question), stored_vector)
        hit85 = "HIT -> cached password answer" if similarity >= 0.85 else "miss -> model called"
        hit90 = "HIT" if similarity >= 0.90 else "miss"
        print(f"{question:<32} {similarity:<10.3f} {hit85:<32} {hit90}   ({note})")

    print()
    with FakeServer(model=FakeChat(name="faq-stand-in", rules=RULES)) as server:
        import anthropic
        client = anthropic.Anthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0, timeout=5.0)
        for question, _ in QUERIES:
            similarity = cosine(embedder.embed(question), stored_vector)
            if similarity >= 0.85:
                print(f"{question!r}: served from cache: {stored_reply!r}")
            else:
                reply = client.messages.create(model="faq-stand-in", max_tokens=50,
                                               messages=[{"role": "user", "content": question}])
                answer = "".join(b.text for b in reply.content if b.type == "text")
                print(f"{question!r}: model called, reply: {answer!r}")
        client.close()

    print()
    print("at threshold 0.85 the ROUTER question was served the PASSWORD answer: a wrong answer,")
    print("delivered faster and cheaper than a correct one. The trade-off IS the threshold, and")
    print("this stand-in embedder (bag of word vectors, order ignored) only shows the MECHANISM;" )
    print("real thresholds are chosen by validating against your own traffic, not by copying a number.")


if __name__ == "__main__":
    main()
