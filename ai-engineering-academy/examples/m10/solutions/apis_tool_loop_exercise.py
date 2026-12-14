"""Reference solution: run a validated local ticket tool loop offline."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import anthropic
from apis_tool_loop import TicketArgs, run_loop, safe_dispatch
from offline_llm.scenarios import lookup_ticket
from offline_llm.server import FakeServer


def main():
    registry = {"lookup_ticket": (TicketArgs, lookup_ticket)}
    with FakeServer() as server:
        client = anthropic.Anthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0)
        response, messages = run_loop(client, "Check T-00001", registry)
        assert response.stop_reason == "end_turn"
        assert messages[-1]["content"][0]["tool_use_id"] == "toolu_fake_1"
        assert "closed" in response.content[0].text
        print("solution: local tool loop reached end_turn")
        print("solution: matching tool result was sent as a user message")
    assert safe_dispatch("unknown", {}, registry)["is_error"]
    assert safe_dispatch("lookup_ticket", {"ticket_id": 0}, registry)["is_error"]
    print("solution: unknown tool and invalid input were rejected")


if __name__ == "__main__":
    main()
