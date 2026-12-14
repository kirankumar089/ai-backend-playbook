"""Reference solution: make an offline, redacted provider call and account for usage."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apis_provider_demo import AnthropicAdapter, canonical_key, redact_request, token_total
from offline_llm.server import FakeServer, REQUEST_LOG


def main():
    with FakeServer() as server:
        adapter = AnthropicAdapter(server.url)
        text, usage = adapter.complete("Please help with this urgent ticket.")
        assert text == "This ticket looks urgent."
        assert token_total("anthropic", usage) > 0
        print("solution: local adapter returned the scripted ticket reply")
        print("solution: usage total is positive:", token_total("anthropic", usage) > 0)
        print("solution: authorization is redacted:", redact_request(REQUEST_LOG[0])["headers"]["authorization"] == "<redacted>")
    request = {"model": "fake-ticket-assistant", "messages": [{"role": "user", "content": "hi"}]}
    assert canonical_key(request) == canonical_key({"messages": request["messages"], "model": request["model"]})
    print("solution: canonical cache key ignores object key order")


if __name__ == "__main__":
    main()
