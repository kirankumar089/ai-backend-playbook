"""Offline tests for the chatbot's backend contract, budget and retries."""
from pathlib import Path
import sys
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "local_chatbot" / "src"))
sys.path.insert(0, str(ROOT.parents[1] / "examples"))
from offline_llm.server import FakeServer
from chatbot import Chatbot, HostedShapedBackend, LocalShapedBackend
from tokenizers import Tokenizer

TOKENIZER = Tokenizer.from_file(str(ROOT.parent / "m09" / "data" / "gpt2_tokenizer.json"))


def make_bot(backend, max_context_tokens=100, attempts=2):
    return Chatbot(backend, TOKENIZER, "You are a concise support assistant.", max_context_tokens=max_context_tokens, attempts=attempts)


@pytest.mark.parametrize("factory", [HostedShapedBackend, LocalShapedBackend])
def test_both_backends_stream_and_return_golden_reply(factory):
    with FakeServer() as server:
        bot = make_bot(factory(server.url))
        assert bot.ask("This ticket looks urgent") == "This ticket looks urgent."
        assert bot.messages[-1]["role"] == "assistant"


def test_budget_drops_old_complete_turns_and_keeps_latest_request():
    bot = make_bot(LocalShapedBackend("http://127.0.0.1:1"), max_context_tokens=18)
    old = [{"role": "user", "content": "old context " * 15}, {"role": "assistant", "content": "old reply " * 15}]
    latest = {"role": "user", "content": "urgent now"}
    kept = bot.budget(old + [latest])
    assert kept[-1] == latest
    assert len(kept) == 1


class FlakyBackend:
    def __init__(self, failures=1):
        self.calls = 0
        self.failures = failures
    def complete(self, system, messages, on_piece=None):
        self.calls += 1
        if self.calls <= self.failures:
            raise OSError("offline simulated failure")
        return "This ticket looks urgent.", {"input_tokens": 1, "output_tokens": 2}


class PartialThenFailBackend:
    def __init__(self):
        self.calls = 0
    def complete(self, system, messages, on_piece=None):
        self.calls += 1
        if on_piece is not None:
            on_piece("Partial ")
        raise OSError("offline simulated failure after a piece")


def test_retry_then_commit_answer(caplog):
    backend = FlakyBackend(failures=2)
    bot = make_bot(backend, attempts=3)
    with caplog.at_level("INFO", logger="local_chatbot"):
        assert bot.ask("urgent") == "This ticket looks urgent."
    assert backend.calls == 3
    assert [m["role"] for m in bot.messages] == ["user", "assistant"]
    assert [m["content"] for m in bot.messages].count("This ticket looks urgent.") == 1
    assert "request_bytes" in caplog.text
    assert "api_key" not in caplog.text.lower()


def test_partial_stream_failure_is_not_retried_or_committed():
    backend = PartialThenFailBackend()
    bot = make_bot(backend)
    shown = []
    with pytest.raises(RuntimeError, match="retry suppressed"):
        bot.ask("urgent", on_piece=shown.append)
    assert backend.calls == 1
    assert shown == ["Partial "]
    assert bot.messages == []
