"""
scenarios: ready-made scripts for FakeChat, so lessons share one stand-in for "a support-ticket assistant".

ticket_assistant() answers three kinds of message the way a real model plausibly could:
  * a question about a ticket id          -> a tool_use block asking for the lookup_ticket tool (a tool call, not an answer)
  * "give me JSON" style requests          -> text containing a JSON object (valid, or deliberately broken when the prompt says 'broken')
  * anything else                          -> a plain text reply that depends on the SYSTEM prompt (a persona), to show what a system prompt does
It is NOT a language model. Its replies are written by hand in this file. That is the point: the code AROUND a model can be studied without one.
"""
import json
import re

from offline_llm.fakechat import FakeChat

TICKETS = {
    "T-00001": {"status": "closed", "priority": "high", "plan": "pro", "resolution_hours": 12.24},
    "T-00002": {"status": "closed", "priority": "normal", "plan": "pro", "resolution_hours": 45.3},
    "T-00003": {"status": "open", "priority": "urgent", "plan": "enterprise", "resolution_hours": None},
}

LOOKUP_TICKET_TOOL = {
    "name": "lookup_ticket",
    "description": "Look up one support ticket by its id (for example T-00001) and return its status, priority, plan and resolution time.",
    "input_schema": {"type": "object", "properties": {"ticket_id": {"type": "string", "description": "Ticket id such as T-00001"}}, "required": ["ticket_id"], "additionalProperties": False},
}


def lookup_ticket(ticket_id):
    """The real function the tool call would run. Returns a dict, or an error dict for an unknown id."""
    return TICKETS.get(ticket_id, {"error": f"no ticket with id {ticket_id}"})


def _tool_call(text, system, tools):
    m = re.search(r"T-\d{5}", text)
    if m and any(t["name"] == "lookup_ticket" for t in tools):
        return [{"type": "text", "text": "I will look that ticket up."}, {"type": "tool_use", "id": "toolu_fake_1", "name": "lookup_ticket", "input": {"ticket_id": m.group(0)}}], "tool_use"
    return [{"type": "text", "text": "I cannot look tickets up without the lookup_ticket tool."}], "end_turn"


def _json_reply(text, system, tools):
    if re.search(r"broken", text, flags=re.I):
        return [{"type": "text", "text": '{"urgent": true, "reason": "site is down"'}], "end_turn"        # missing closing brace on purpose
    return [{"type": "text", "text": json.dumps({"urgent": True, "reason": "site is down", "confidence": 0.9})}], "end_turn"


def _persona(text, system, tools):
    if re.search(r"terse|one word", system, flags=re.I):
        return [{"type": "text", "text": "Urgent."}], "end_turn"
    if re.search(r"friendly", system, flags=re.I):
        return [{"type": "text", "text": "Thanks for reaching out! That sounds urgent, and I am escalating it right now."}], "end_turn"
    return [{"type": "text", "text": "This ticket looks urgent."}], "end_turn"


def ticket_assistant(max_context_tokens=2000):
    return FakeChat(name="fake-ticket-assistant", max_context_tokens=max_context_tokens,
                    rules=[(r"T-\d{5}", _tool_call), (r"\bjson\b", _json_reply), (r"urgent|down|outage|cannot|help", _persona)])
