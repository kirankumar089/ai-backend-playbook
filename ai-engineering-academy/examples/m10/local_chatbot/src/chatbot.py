"""Offline chatbot with hosted-shaped and Ollama-shaped backends."""
from __future__ import annotations
import json
import logging
import os
import time
from pathlib import Path
from typing import Protocol
import httpx
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[4]
TOKENIZER_PATH = ROOT / "examples" / "m09" / "data" / "gpt2_tokenizer.json"
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("local_chatbot")


class Backend(Protocol):
    def complete(self, system: str, messages: list[dict[str, str]], on_piece=None) -> tuple[str, dict[str, int]]: ...


class HostedShapedBackend:
    """Real Anthropic SDK pointed at local FakeServer; not a real provider call."""
    def __init__(self, base_url: str, api_key: str = "offline-placeholder", timeout: float = 3.0):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=0)

    def complete(self, system: str, messages: list[dict[str, str]], on_piece=None) -> tuple[str, dict[str, int]]:
        with self.client.messages.stream(model="fake-ticket-assistant", max_tokens=100, system=system, messages=messages) as stream:
            parts = []
            for piece in stream.text_stream:
                parts.append(piece)
                if on_piece is not None:
                    on_piece(piece)
            final = stream.get_final_message()
        usage = {"input_tokens": final.usage.input_tokens, "output_tokens": final.usage.output_tokens}
        return "".join(parts), usage


class LocalShapedBackend:
    """httpx client for the local-server Ollama route, with the server's JSON-lines stream."""
    def __init__(self, base_url: str, timeout: float = 3.0):
        self.base_url, self.timeout = base_url.rstrip("/"), timeout

    def complete(self, system: str, messages: list[dict[str, str]], on_piece=None) -> tuple[str, dict[str, int]]:
        body = {"model": "fake-ticket-assistant", "messages": ([{"role": "system", "content": system}] if system else []) + messages, "stream": True}
        parts, usage = [], {"input_tokens": 0, "output_tokens": 0}
        with httpx.stream("POST", self.base_url + "/api/chat", json=body, timeout=self.timeout) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                item = json.loads(line)
                piece = item["message"]["content"]
                parts.append(piece)
                if piece and on_piece is not None:
                    on_piece(piece)
                if item.get("done"):
                    usage = {"input_tokens": item.get("prompt_eval_count", 0), "output_tokens": item.get("eval_count", 0)}
        return "".join(parts), usage


class Chatbot:
    def __init__(self, backend: Backend, tokenizer: Tokenizer, system: str, max_context_tokens: int = 120, attempts: int = 2):
        self.backend, self.tokenizer, self.system = backend, tokenizer, system
        self.max_context_tokens, self.attempts = max_context_tokens, attempts
        self.messages: list[dict[str, str]] = []

    def token_count(self, text: str) -> int:
        return len(self.tokenizer.encode(text).ids)

    def budget(self, messages: list[dict[str, str]]) -> list[dict[str, str]]:
        kept = list(messages)
        def total() -> int:
            text = self.system + "\n" + "\n".join(m["role"] + ": " + m["content"] for m in kept)
            return self.token_count(text)
        # Preserve the current user request; discard the oldest complete turns first.
        while total() > self.max_context_tokens and len(kept) > 1:
            if kept[0]["role"] == "user" and len(kept) > 2:
                del kept[:2]
            else:
                del kept[0]
        if total() > self.max_context_tokens:
            raise ValueError("system prompt and latest message exceed local token budget")
        return kept

    def ask(self, text: str, on_piece=None) -> str:
        candidate = self.budget(self.messages + [{"role": "user", "content": text}])
        last_error = None
        for attempt in range(self.attempts):
            started = time.monotonic()
            pieces_emitted = False

            def publish(piece):
                nonlocal pieces_emitted
                if piece:
                    pieces_emitted = True
                    if on_piece is not None:
                        on_piece(piece)

            try:
                answer, usage = self.backend.complete(self.system, candidate, on_piece=publish if on_piece is not None else None)
                self.messages = candidate + [{"role": "assistant", "content": answer}]
                request_size = sum(len(m["content"].encode("utf-8")) for m in candidate)
                response_size = len(answer.encode("utf-8"))
                logger.info(json.dumps({"event": "chat_complete", "request_bytes": request_size, "response_bytes": response_size,
                                        "input_tokens": usage["input_tokens"], "output_tokens": usage["output_tokens"],
                                        "attempt": attempt + 1, "elapsed_seconds": round(time.monotonic() - started, 6)}))
                return answer
            except (httpx.HTTPError, TimeoutError, OSError) as exc:
                last_error = exc
                if pieces_emitted:
                    raise RuntimeError("chat backend failed after streamed output; retry suppressed") from last_error
                if attempt + 1 < self.attempts:
                    time.sleep(0.01 * (2 ** attempt))
        raise RuntimeError("chat backend failed after configured attempts") from last_error


def make_chatbot(backend_name: str, base_url: str, system: str = "You are a concise support assistant.", max_context_tokens: int = 120) -> Chatbot:
    tokenizer = Tokenizer.from_file(str(TOKENIZER_PATH))
    if backend_name == "hosted-shaped":
        backend: Backend = HostedShapedBackend(base_url)
    elif backend_name == "local-shaped":
        backend = LocalShapedBackend(base_url)
    else:
        raise ValueError("backend must be hosted-shaped or local-shaped")
    return Chatbot(backend, tokenizer, system, max_context_tokens=max_context_tokens)


def main() -> None:
    backend_name = os.environ.get("CHAT_BACKEND", "local-shaped")
    base_url = os.environ.get("CHAT_BASE_URL", "http://127.0.0.1:11434")
    bot = make_chatbot(backend_name, base_url)
    print("Type a support question; type quit to stop.")
    while True:
        question = input("you> ")
        if question.strip().lower() == "quit":
            break
        print("assistant> ", end="", flush=True)
        bot.ask(question, on_piece=lambda piece: print(piece, end="", flush=True))
        print()


if __name__ == "__main__":
    main()
