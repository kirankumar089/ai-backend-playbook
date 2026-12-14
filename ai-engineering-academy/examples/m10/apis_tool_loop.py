"""Tool loop using the real Anthropic SDK against the local FakeServer only."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import anthropic
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from offline_llm.scenarios import LOOKUP_TICKET_TOOL, lookup_ticket
from offline_llm.server import FakeServer, REQUEST_LOG


class TicketArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ticket_id: str = Field(pattern=r"^T-\d{5}$")


def safe_dispatch(name, raw_input, registry, max_chars=96):
    """Validate untrusted arguments, call an allow-listed function, and bound its reply."""
    entry = registry.get(name)
    if entry is None:
        return {"content": "tool is not allow-listed", "is_error": True}
    schema, function = entry
    try:
        args = schema.model_validate(raw_input)
    except ValidationError:
        return {"content": "tool arguments failed validation", "is_error": True}
    try:
        value = function(**args.model_dump())
    except Exception:
        return {"content": "tool failed; details are in the protected server log", "is_error": True}
    text = json.dumps(value, sort_keys=True, separators=(",", ":"))
    if len(text) > max_chars:
        text = text[:max_chars] + "...[truncated]"
    return {"content": text, "is_error": False}


def results_for(blocks, registry):
    """Execute all tool_use blocks and return their tool_result blocks together."""
    results = []
    for block in blocks:
        if block.type != "tool_use":
            continue
        outcome = safe_dispatch(block.name, block.input, registry)
        result = {"type": "tool_result", "tool_use_id": block.id, "content": outcome["content"]}
        if outcome["is_error"]:
            result["is_error"] = True
        results.append(result)
    return results


def run_loop(client, user_text, registry, max_turns=4):
    messages = [{"role": "user", "content": user_text}]
    for _ in range(max_turns):
        response = client.messages.create(
            model="fake-ticket-assistant", max_tokens=128,
            system="You may request a ticket lookup.", messages=messages,
            tools=[LOOKUP_TICKET_TOOL],
        )
        if response.stop_reason != "tool_use":
            return response, messages
        messages.append({"role": "assistant", "content": response.content})
        results = results_for(response.content, registry)
        if results:
            messages.append({"role": "user", "content": results})
    raise RuntimeError("tool iteration cap reached")


def main():
    registry = {"lookup_ticket": (TicketArgs, lookup_ticket)}
    with FakeServer() as server:
        client = anthropic.Anthropic(api_key="offline-placeholder", base_url=server.url, max_retries=0)
        final, history = run_loop(client, "What is the status of T-00003?", registry)
        print("final stop_reason:", final.stop_reason)
        print("final text:", final.content[0].text)
        print("conversation roles:", ",".join(item["role"] for item in history))
        sent_tool_result = history[-1]["content"][0]
        print("result block:", json.dumps(sent_tool_result, sort_keys=True))
        request = REQUEST_LOG[0]["body"]
        print("declared tool:", request["tools"][0]["name"], "with input_schema properties:", ",".join(sorted(request["tools"][0]["input_schema"]["properties"])))
        print("round-trip local HTTP calls:", len(REQUEST_LOG), "(tool request, then final answer request)")

    print("unknown tool:", safe_dispatch("delete_all", {}, registry)["content"])
    print("bad arguments:", safe_dispatch("lookup_ticket", {"ticket_id": 7}, registry)["content"])
    def broken_tool(ticket_id):
        raise RuntimeError("private exception detail")
    broken = {"lookup_ticket": (TicketArgs, broken_tool)}
    print("function exception is_error:", safe_dispatch("lookup_ticket", {"ticket_id": "T-00001"}, broken)["is_error"])
    print("parallel results share one user message:", len(results_for([
        type("Block", (), {"type": "tool_use", "name": "lookup_ticket", "input": {"ticket_id": "T-00001"}, "id": "tool-a"})(),
        type("Block", (), {"type": "tool_use", "name": "lookup_ticket", "input": {"ticket_id": "T-00002"}, "id": "tool-b"})(),
    ], registry)))
    print("bounded output ends with truncation marker:", safe_dispatch("lookup_ticket", {"ticket_id": "T-00001"}, registry, max_chars=8)["content"].endswith("...[truncated]"))

    class RepeatingClient:
        class Messages:
            calls = 0
            def create(self, **kwargs):
                self.calls += 1
                block = type("Block", (), {"type": "tool_use", "name": "lookup_ticket", "input": {"ticket_id": "T-00001"}, "id": f"tool-{self.calls}"})()
                return type("Response", (), {"stop_reason": "tool_use", "content": [block]})()
        messages = Messages()

    repeating = RepeatingClient()
    try:
        run_loop(repeating, "repeat", registry, max_turns=4)
    except RuntimeError as exc:
        print("iteration cap:", str(exc), "requests:", repeating.messages.calls)


if __name__ == "__main__":
    main()
