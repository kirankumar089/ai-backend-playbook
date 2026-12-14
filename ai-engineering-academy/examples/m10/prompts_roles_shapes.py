"""
Module 10 / Lesson "prompting": messages and roles as DATA, and where the system prompt goes in each API shape.

The same one-turn conversation ("you are terse" + one user message) is sent three ways, all against the offline
stand-in server (examples/offline_llm/server.py):
  1. the REAL anthropic client  -> POST /v1/messages          system prompt is a TOP-LEVEL body field
  2. the REAL openai client     -> POST /v1/chat/completions  system prompt is a MESSAGE with role "system" (or "developer")
  3. the Ollama shape via httpx -> POST /api/chat             system prompt is a MESSAGE with role "system"
The server logs every request body (REQUEST_LOG), so the lesson can show what actually went over the wire.

Also: the stand-in's reply changes when the system prompt's words change (its rules are regexes over your text:
a puppet). A real model follows instructions imperfectly; that is NOT demonstrated here.

Run from examples/m10:  python prompts_roles_shapes.py     (offline; no key)
"""
import json
import sys
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # so `offline_llm` imports
import anthropic                                      # noqa: E402
import openai                                         # noqa: E402
from offline_llm.server import FakeServer, REQUEST_LOG  # noqa: E402

SYSTEM = "You are the Meridian support assistant. Be terse."
USER = "a customer says the site is down"


def show(tag, entry, keys):
    body = entry["body"]
    print(f"\n{tag}: POST {entry['path']}   (headers the library sent: {json.dumps(entry['headers'])})")
    for k in keys:
        v = body.get(k, "<absent>")
        if k == "messages":
            v = json.dumps(v)
        print(f"  {k} = {v}")


def main():
    with FakeServer() as srv:
        # 1 ---- Anthropic Messages shape -------------------------------------------------------------
        ac = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)
        r1 = ac.messages.create(model="<model-id>", max_tokens=64, system=SYSTEM,
                                messages=[{"role": "user", "content": USER}])
        show("1 Anthropic client", REQUEST_LOG[-1], ["model", "system", "messages", "max_tokens"])
        print(f"  reply: stop_reason={r1.stop_reason} text={r1.content[0].text!r} "
              f"usage={r1.usage.input_tokens}+{r1.usage.output_tokens} tokens")

        # 2 ---- OpenAI Chat Completions shape --------------------------------------------------------
        oc = openai.OpenAI(api_key="sk-offline-no-real-key", base_url=srv.url + "/v1")
        r2 = oc.chat.completions.create(model="<model-id>",
                                        messages=[{"role": "system", "content": SYSTEM},
                                                  {"role": "user", "content": USER}])
        show("2 OpenAI client", REQUEST_LOG[-1], ["model", "messages"])
        print(f"  reply: choices[0].message.content={r2.choices[0].message.content!r} "
              f"usage={r2.usage.prompt_tokens}+{r2.usage.completion_tokens} tokens (total {r2.usage.total_tokens})")

        # the same shape with a "developer" message: our stand-in folds both roles into its system prompt;
        # what a real provider does with each role is a documentation question this course does not test
        r2b = oc.chat.completions.create(model="<model-id>",
                                         messages=[{"role": "developer", "content": SYSTEM},
                                                   {"role": "user", "content": USER}])
        show("2b OpenAI client, role 'developer'", REQUEST_LOG[-1], ["messages"])
        print(f"  reply: {r2b.choices[0].message.content!r}  (the stand-in treats developer like system)")

        # 3 ---- Ollama shape, raw HTTP ----------------------------------------------------------------
        ollama_body = {"model": "fake-ticket-assistant", "stream": False,
                       "messages": [{"role": "system", "content": SYSTEM},
                                    {"role": "user", "content": USER}]}
        r3 = httpx.post(srv.url + "/api/chat", json=ollama_body, timeout=10)
        show("3 Ollama shape (httpx)", {"path": "/api/chat", "headers": {"content-type": "application/json"},
                                        "body": ollama_body}, ["model", "messages", "stream"])
        body3 = r3.json()
        print(f"  reply: message.content={body3['message']['content']!r} done={body3['done']} "
              f"prompt_eval_count={body3.get('prompt_eval_count')} eval_count={body3.get('eval_count')}")

        # ---- what the system prompt DOES in the stand-in (a puppet) ----------------------------------
        print("\nThe stand-in's reply depends on the system prompt's WORDS (its rules are regexes):")
        for system in ["You are the Meridian support assistant. Be terse.",
                       "You are the Meridian support assistant. Be friendly and warm.",
                       "You are the Meridian support assistant."]:
            r = ac.messages.create(model="<model-id>", max_tokens=64, system=system,
                                   messages=[{"role": "user", "content": USER}])
            print(f"  system={system!r}\n  -> {r.content[0].text!r}")
        print("  The three replies are hand-written in scenarios.py, matched by regex over the system text.")
        print("  A real model follows instructions imperfectly; that is not demonstrated by a stand-in.")


if __name__ == "__main__":
    main()
