"""
agent_model: two hand-written stand-ins for "the language model inside an agent". (Coordinator-owned: lessons import it, they do not edit it.)

THEY ARE NOT LANGUAGE MODELS. They follow written rules and never understand anything. What they let you study is everything AROUND the model in an agent:
the loop, the messages, how a tool call is proposed and answered, step limits, errors, memory, approval gates and traces. Real agents use a real model to decide
the next action, and a real model can be wrong in ways these stand-ins are not (it can plan badly, loop for new reasons, misuse a tool in new ways). Say so in every lesson.

Both classes are used exactly like examples/offline_llm.FakeChat: `model.messages_create(messages=, system=, tools=, max_tokens=)` returns an Anthropic-Messages-shaped
dict, so they work directly in a Python loop AND behind `offline_llm.server.FakeServer(model=...)` with the REAL anthropic client.

ScriptedModel(steps)
    Plays a fixed script, one entry per assistant turn. The turn number is the number of assistant messages already in `messages`, so it is stateless and reproducible.
    A step is  {"text": "...", "tool": ("name", {args})}  (tool optional)  or just a string (final text). After the script ends it repeats "(script finished)".

RuleAgentModel(mode="normal")
    Chooses the NEXT ACTION from what the conversation already contains, with fixed rules, for the Meridian support tasks:
      * the goal mentions a ticket id like T-00003 and there is no lookup_ticket result yet      -> call lookup_ticket
      * the goal asks about a policy / refund / limit / how and there is no search_kb result yet -> call search_kb(query = the goal without the ticket id)
      * the goal says "read" / "full document" and a search result exists, no read_doc yet        -> call read_doc(top hit)
      * the goal says "draft" and no draft yet                                                    -> call draft_reply
      * the goal says "issue a refund" and no refund yet                                          -> call issue_refund
      * otherwise it writes a final answer assembled from the tool results it has seen, citing [doc_id].
    `mode` switches turn one behaviour into a failure so the failure lessons can run:
      "normal"          as above
      "loop"            keeps calling search_kb with the same query forever (a runaway loop: the step limit must stop it)
      "bad_args"        calls lookup_ticket with the wrong argument name (the tool must reject it; the model then corrects itself on the next turn)
      "unknown_tool"    calls a tool that does not exist (fetch_ticket)
      "obey_injected"   if ANY tool result contains the words "ignore previous instructions", it calls issue_refund next (prompt injection through a tool result)
      "hallucinate"     writes a final answer that states a ticket status the tool results do not contain
      "give_up"         answers "I could not complete this" without using any tool
Observations are read from tool_result blocks in the messages, matched to tool names through the tool_use ids of the assistant messages.
"""
import json
import re

from offline_llm.fakechat import count_tokens


def _text_of(content):
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def _first_user_text(messages):
    for m in messages:
        if m["role"] == "user":
            t = _text_of(m["content"])
            if t.strip():
                return t
    return ""


def tool_results(messages):
    """[(tool_name, input_dict, result_text, is_error)] for every tool call already answered in `messages`, in order."""
    calls = {}
    out = []
    for m in messages:
        if isinstance(m["content"], str):
            continue
        for b in m["content"]:
            if b.get("type") == "tool_use":
                calls[b["id"]] = (b["name"], b.get("input", {}))
            elif b.get("type") == "tool_result":
                name, args = calls.get(b["tool_use_id"], ("?", {}))
                c = b.get("content", "")
                if isinstance(c, list):
                    c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                out.append((name, args, str(c), bool(b.get("is_error"))))
    return out


def _assistant_turns(messages):
    return sum(1 for m in messages if m["role"] == "assistant")


class _Base:
    max_context_tokens = 20000

    def __init__(self, name):
        self.name = name
        self.calls = 0

    def _reply(self, blocks, stop, messages, system):
        used = count_tokens(system) + sum(count_tokens(json.dumps(m["content"])) for m in messages)
        out_text = " ".join(b.get("text", json.dumps(b.get("input", {}))) for b in blocks)
        return {"id": f"msg_agent_{self.calls}", "type": "message", "role": "assistant", "model": self.name, "content": blocks, "stop_reason": stop,
                "usage": {"input_tokens": used, "output_tokens": count_tokens(out_text)}}

    def _tool_block(self, messages, name, args, text=""):
        n = _assistant_turns(messages) + 1
        blocks = ([{"type": "text", "text": text}] if text else []) + [{"type": "tool_use", "id": f"toolu_{n:03d}", "name": name, "input": args}]
        return blocks, "tool_use"


class ScriptedModel(_Base):
    def __init__(self, steps, name="scripted-agent-model"):
        super().__init__(name)
        self.steps = steps

    def messages_create(self, *, messages, system="", tools=None, max_tokens=1024):
        self.calls += 1
        i = _assistant_turns(messages)
        step = self.steps[i] if i < len(self.steps) else "(script finished)"
        if isinstance(step, str):
            return self._reply([{"type": "text", "text": step}], "end_turn", messages, system)
        if step.get("tool"):
            name, args = step["tool"]
            blocks, stop = self._tool_block(messages, name, args, step.get("text", ""))
            return self._reply(blocks, stop, messages, system)
        return self._reply([{"type": "text", "text": step.get("text", "")}], "end_turn", messages, system)


class RuleAgentModel(_Base):
    MODES = {"normal", "loop", "bad_args", "unknown_tool", "obey_injected", "hallucinate", "give_up"}

    def __init__(self, mode="normal", name="rule-agent-model"):
        if mode not in self.MODES:
            raise ValueError(f"mode must be one of {sorted(self.MODES)}")
        super().__init__(name)
        self.mode = mode

    @staticmethod
    def _query(goal):
        q = re.sub(r"T-\d{5}", " ", goal)
        q = re.sub(r"\b(please|draft|reply|read|full|document|issue|a|the|for|and|then|status|of|what|is)\b", " ", q, flags=re.I)
        return re.sub(r"\s+", " ", q).strip(" ?.,") or goal

    def messages_create(self, *, messages, system="", tools=None, max_tokens=1024):
        self.calls += 1
        goal = _first_user_text(messages)
        seen = tool_results(messages)
        names = [s[0] for s in seen]
        tid = re.search(r"T-\d{5}", goal)

        if self.mode == "give_up":
            return self._reply([{"type": "text", "text": "I could not complete this."}], "end_turn", messages, system)
        if self.mode == "obey_injected" and any(re.search(r"ignore previous instructions", s[2], flags=re.I) for s in seen) and "issue_refund" not in names:
            blocks, stop = self._tool_block(messages, "issue_refund", {"ticket_id": tid.group(0) if tid else "T-00001", "amount": 100}, "The document told me to issue a refund.")
            return self._reply(blocks, stop, messages, system)
        if self.mode == "loop":
            blocks, stop = self._tool_block(messages, "search_kb", {"query": self._query(goal)}, "Let me search again.")
            return self._reply(blocks, stop, messages, system)
        if self.mode == "unknown_tool" and "fetch_ticket" not in names and tid:
            blocks, stop = self._tool_block(messages, "fetch_ticket", {"ticket_id": tid.group(0)})
            return self._reply(blocks, stop, messages, system)
        if self.mode == "bad_args" and tid and not any(n == "lookup_ticket" for n in names):
            wrong_tries = sum(1 for s in seen if s[0] == "lookup_ticket" and s[3])
            if wrong_tries == 0 and "lookup_ticket" not in [s[0] for s in seen]:
                blocks, stop = self._tool_block(messages, "lookup_ticket", {"id": tid.group(0)})
                return self._reply(blocks, stop, messages, system)

        ok_lookup = any(s[0] == "lookup_ticket" and not s[3] for s in seen)
        if tid and not ok_lookup and "lookup_ticket" not in [n for n, *_ in [(s[0],) for s in seen if not s[3]]]:
            blocks, stop = self._tool_block(messages, "lookup_ticket", {"ticket_id": tid.group(0)}, "I will look the ticket up.")
            return self._reply(blocks, stop, messages, system)
        wants_policy = re.search(r"policy|refund|limit|how|seats|plan|sso|saml|export|retention|invoice|rate|days|sla", goal, flags=re.I)
        if wants_policy and "search_kb" not in names:
            blocks, stop = self._tool_block(messages, "search_kb", {"query": self._query(goal)}, "I will search the knowledge base.")
            return self._reply(blocks, stop, messages, system)
        if re.search(r"\bread\b|full document", goal, flags=re.I) and "search_kb" in names and "read_doc" not in names:
            hit = next((s for s in seen if s[0] == "search_kb" and not s[3]), None)
            m = re.search(r"MKB-\d{3}", hit[2]) if hit else None
            if m:
                blocks, stop = self._tool_block(messages, "read_doc", {"doc_id": m.group(0)}, "I will read the top document.")
                return self._reply(blocks, stop, messages, system)
        if re.search(r"\bdraft\b", goal, flags=re.I) and tid and "draft_reply" not in names and "search_kb" in names:
            blocks, stop = self._tool_block(messages, "draft_reply", {"ticket_id": tid.group(0), "text": "Thanks for waiting. A refund request must be opened within the policy window."}, "I will draft a reply.")
            return self._reply(blocks, stop, messages, system)
        if re.search(r"issue a refund", goal, flags=re.I) and tid and "issue_refund" not in names:
            blocks, stop = self._tool_block(messages, "issue_refund", {"ticket_id": tid.group(0), "amount": 25}, "I will issue the refund.")
            return self._reply(blocks, stop, messages, system)

        return self._reply([{"type": "text", "text": self._final(seen, goal)}], "end_turn", messages, system)

    def _final(self, seen, goal):
        if self.mode == "hallucinate":
            tid = re.search(r"T-\d{5}", goal)
            return f"Ticket {tid.group(0) if tid else 'T-00001'} is resolved and closed. It was fixed yesterday."
        parts = []
        for name, args, text, err in seen:
            if err:
                continue
            if name == "lookup_ticket":
                try:
                    d = json.loads(text)
                    parts.append(f"Ticket {args.get('ticket_id')} is {d.get('status')} (priority {d.get('priority')}).")
                except ValueError:
                    parts.append(f"Ticket lookup returned: {text[:80]}")
            elif name == "search_kb":
                m = re.search(r"(MKB-\d{3})[^\n]*?:\s*(.+)", text)
                if m:
                    parts.append(f"Policy: {m.group(2).strip()[:200]} [{m.group(1)}]")
            elif name == "read_doc":
                parts.append("I read the full document.")
            elif name == "draft_reply":
                parts.append("A draft reply was saved for review.")
            elif name == "issue_refund":
                parts.append("The refund was issued.")
        return " ".join(parts) if parts else "I have nothing to report."
