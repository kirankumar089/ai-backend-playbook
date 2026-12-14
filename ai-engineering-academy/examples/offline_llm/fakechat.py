"""
fakechat: a scripted stand-in for a chat model, behind the request and response SHAPE that real chat APIs use.

It is NOT a language model and it does not understand anything. It matches simple patterns in the last user message and returns what a
real model might return, so that you can study everything AROUND the model: how a conversation is represented as a list of messages,
how a system prompt is passed, how a tool call comes back and how its result goes in, how structured output is validated, how token
usage is counted and how errors are handled. Swap it for a real client later and the surrounding code does not change.

The message shape follows the three families documented by the providers (read 12-13 December 2026):
  * OpenAI Chat Completions: request {model, messages:[{role, content}]}; a system or developer message is a message with that role;
    the text is at choices[0].message.content; usage fields are prompt_tokens, completion_tokens, total_tokens.
  * Anthropic Messages (the Anthropic SDK docs): request {model, max_tokens, system, messages}; response.content is a LIST of blocks
    (text, tool_use); tool_use blocks carry id, name, input; a tool result goes back as a user message holding a tool_result block with
    the matching tool_use_id; response.stop_reason is "end_turn" or "tool_use"; usage has input_tokens and output_tokens.
  * Ollama /api/chat: request {model, messages:[{role, content}], stream}; response {message:{role, content}, done}.
We implement the Anthropic-style shape (blocks, tool_use, tool_result) because it makes tool calls explicit, and show the other two as converters.
"""
import json
import re

from offline_llm.toylm import tokenize


def count_tokens(text):
    """A crude token count for the stand-in: word pieces and punctuation. Real counts come from the provider's tokenizer and differ."""
    return len(re.findall(r"\w+|[^\w\s]", text))


class FakeChat:
    """A scripted chat model. `rules` is a list of (regex, handler); the first rule whose regex matches the last user text wins."""

    def __init__(self, name="fake-model-1", rules=None, max_context_tokens=2000):
        self.name = name
        self.rules = rules or []
        self.max_context_tokens = max_context_tokens
        self.calls = 0

    def messages_create(self, *, messages, system="", tools=None, max_tokens=1024):
        self.calls += 1
        used = count_tokens(system) + sum(count_tokens(json.dumps(m["content"])) for m in messages)
        if used > self.max_context_tokens:
            return {"type": "error", "error": {"type": "invalid_request_error", "message": f"prompt is {used} tokens, over the {self.max_context_tokens} limit"}}
        last = messages[-1]
        if last["role"] == "user" and isinstance(last["content"], list) and last["content"] and last["content"][0].get("type") == "tool_result":
            text_in = " ".join(str(b["content"]) for b in last["content"])
            return self._reply([{"type": "text", "text": f"Based on the tool result: {text_in}"}], "end_turn", used)
        user_text = last["content"] if isinstance(last["content"], str) else " ".join(b.get("text", "") for b in last["content"])
        for pattern, handler in self.rules:
            if re.search(pattern, user_text, flags=re.I):
                blocks, stop = handler(user_text, system, tools or [])
                return self._reply(blocks, stop, used)
        return self._reply([{"type": "text", "text": "I do not have a scripted answer for that."}], "end_turn", used)

    def _reply(self, blocks, stop, used):
        out_text = " ".join(b.get("text", json.dumps(b.get("input", {}))) for b in blocks)
        return {"id": f"msg_fake_{self.calls}", "type": "message", "role": "assistant", "model": self.name, "content": blocks, "stop_reason": stop,
                "usage": {"input_tokens": used, "output_tokens": count_tokens(out_text)}}


def to_openai_style(response):
    """The same reply, reshaped the way OpenAI Chat Completions returns it (documented field names; this is a reshaping, not a real response)."""
    text = "".join(b["text"] for b in response["content"] if b["type"] == "text")
    u = response["usage"]
    return {"choices": [{"message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": u["input_tokens"], "completion_tokens": u["output_tokens"], "total_tokens": u["input_tokens"] + u["output_tokens"]}}


def to_ollama_style(response):
    """The same reply, reshaped the way Ollama's /api/chat returns it."""
    text = "".join(b["text"] for b in response["content"] if b["type"] == "text")
    return {"message": {"role": "assistant", "content": text}, "done": True}
