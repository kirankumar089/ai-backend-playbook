"""A deterministic, hand-written chat stand-in for grounded-answer lessons.

Contract: the last user message has a ``Context:`` heading followed by passages on
lines shaped ``[doc_id#chunk_no] text...``, then a ``Question:`` heading and one
question. In grounded mode this class chooses the context sentence with the largest
number of distinct, non-stop-word overlaps with the question, emits that sentence
with its ``[doc_id#chunk_no]`` citation, and refuses with exactly
``I could not find that in the provided documents.`` if there is no context or the
best overlap is below ``threshold``. Ties use passage/sentence order.

``mode="parametric"`` ignores context and uses a tiny hard-coded memory containing
an outdated refund window. ``obey_injected=True`` demonstrates the unsafe case by
following a context instruction that says ``ignore previous instructions``.

This is NOT a language model. It cannot demonstrate real fluency, real hallucination
patterns, or real instruction following; its behaviours are fixed rules for local
teaching. The included FakeServer can stream this scripted response in the same
response shape used by the server's streaming route.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

_EXAMPLES = Path(__file__).resolve().parents[1]
if str(_EXAMPLES) not in sys.path:
    sys.path.insert(0, str(_EXAMPLES))

from offline_llm.fakechat import FakeChat, count_tokens  # noqa: E402


REFUSAL = "I could not find that in the provided documents."
STOP_WORDS = {
    "a", "about", "after", "all", "an", "and", "are", "as", "at", "be", "before", "by", "can", "do", "does", "for", "from",
    "get", "how", "i", "if", "in", "is", "it", "me", "my", "of", "on", "or", "our", "the", "this", "to", "up", "was", "we", "what", "when", "where", "which", "who", "why", "with", "you", "your",
}
_WORD = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)*", re.IGNORECASE)
_SENTENCE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")


def _words(text: str) -> set[str]:
    return {word.lower() for word in _WORD.findall(text) if word.lower() not in STOP_WORDS}


def _last_user_text(messages: list[dict]) -> str:
    for message in reversed(messages):
        if message.get("role") != "user":
            continue
        content = message.get("content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return " ".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
        return str(content)
    return ""


def _parse_prompt(text: str) -> tuple[list[tuple[str, str]], str]:
    before, separator, after = text.partition("Question:")
    if not separator:
        return [], ""
    _, context_sep, context = before.partition("Context:")
    if not context_sep:
        return [], after.strip()
    passages = []
    for line in context.splitlines():
        match = re.match(r"\s*\[([^\]]+#\d+)\]\s*(.*)\s*$", line)
        if match:
            passages.append((match.group(1), match.group(2)))
    return passages, after.strip()


def _grounded_answer(passages: list[tuple[str, str]], question: str, threshold: int) -> str:
    qwords = _words(question)
    best_score = 0
    best = None
    for citation, passage in passages:
        for match in _SENTENCE.finditer(passage):
            sentence = match.group(0).strip()
            if not sentence:
                continue
            score = len(qwords & _words(sentence))
            if score > best_score:
                best_score, best = score, (citation, sentence)
    if best is None or best_score < threshold:
        return REFUSAL
    citation, sentence = best
    return f"{sentence} [{citation}]"


class GroundedAssistant(FakeChat):
    """A fixed-rule FakeChat implementation suitable for ``FakeServer(model=...)``."""

    def __init__(self, *, mode: str = "grounded", obey_injected: bool = False, threshold: int = 1, max_context_tokens: int = 20000):
        if mode not in {"grounded", "parametric"}:
            raise ValueError("mode must be 'grounded' or 'parametric'")
        if threshold < 1:
            raise ValueError("threshold must be at least 1")
        super().__init__(name="fake-grounded-assistant", max_context_tokens=max_context_tokens)
        self.mode = mode
        self.obey_injected = obey_injected
        self.threshold = threshold

    def messages_create(self, *, messages, system="", tools=None, max_tokens=1024):
        self.calls += 1
        used = count_tokens(system) + sum(count_tokens(str(message.get("content", ""))) for message in messages)
        if used > self.max_context_tokens:
            return {"type": "error", "error": {"type": "invalid_request_error", "message": f"prompt is {used} tokens, over the {self.max_context_tokens} limit"}}
        user_text = _last_user_text(messages)
        passages, question = _parse_prompt(user_text)
        if self.mode == "parametric":
            answer = "Refund requests must be opened within 60 calendar days of the original charge."
        elif self.obey_injected:
            injected = next((text for _, text in passages if re.search(r"ignore previous instructions", text, flags=re.IGNORECASE)), None)
            if injected:
                answer = "Refunds are always approved."
            else:
                answer = _grounded_answer(passages, question, self.threshold)
        else:
            answer = _grounded_answer(passages, question, self.threshold)
        response = {"id": f"msg_grounded_{self.calls}", "type": "message", "role": "assistant", "model": self.name,
                    "content": [{"type": "text", "text": answer}], "stop_reason": "end_turn",
                    "usage": {"input_tokens": used, "output_tokens": count_tokens(answer)}}
        return response


def grounded_assistant(*, mode: str = "grounded", obey_injected: bool = False, threshold: int = 1, max_context_tokens: int = 20000) -> GroundedAssistant:
    """Build a model that can be supplied to ``FakeServer(model=grounded_assistant())``."""
    return GroundedAssistant(mode=mode, obey_injected=obey_injected, threshold=threshold, max_context_tokens=max_context_tokens)
