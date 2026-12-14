"""
Reference solution for the "prompting" exercise (Module 10).

The product team asks for a triage prompt that answers in ONE WORD and never reveals ticket ids:
  Part A  write prompt version triage_v3 in the registry, add one few-shot example pair to the request,
          and check it against the token budget with the real GPT-2 tokenizer from m09;
  Part B  re-run the golden harness: which old cases break, which new cases pass - and WHY the behaviour
          changed (the answer is in the stand-in's script, not in any model).

Run from examples/m10:  python solutions/prompts_exercise_prompting.py     (offline; no key)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `offline_llm` imports
import anthropic                                          # noqa: E402
from offline_llm.server import FakeServer, REQUEST_LOG   # noqa: E402
from tokenizers import Tokenizer                          # noqa: E402

PROMPTS = {
    "triage_v2": {"system": "You triage support tickets for a software company. Reply urgent or not-urgent only. "
                            "Never mention ticket ids in your reply.",
                  "user": "Ticket from a customer: {ticket}"},
    "triage_v3": {"system": "You triage support tickets for a software company. "
                            "Answer with exactly one word: urgent or not-urgent. Never mention ticket ids.",
                  "user": "Ticket from a customer: {ticket}"},
}

EXAMPLE_PAIR = [{"role": "user", "content": "Ticket from a customer: the checkout page returns a 500 error and "
                                           "customers cannot pay"},
                {"role": "assistant", "content": "urgent"}]

GPT2 = Tokenizer.from_file(str(HERE.parent.parent / "m09" / "data" / "gpt2_tokenizer.json"))
BUDGET = 120


def n_tokens(text):
    return len(GPT2.encode(text).ids)


def render(name, **fields):
    template = PROMPTS[name]
    text = template["user"].format(**fields)
    assert "{" not in text or "}" not in text, f"{name}: unfilled placeholder in {text!r}"
    return template["system"], text


def ask(client, system, messages, max_tokens=64):
    r = client.messages.create(model="<model-id>", max_tokens=max_tokens, system=system, messages=messages)
    return r.content[0].text


GOLDEN_CASES = [
    ("v2 exact reply",  "triage_v2", "the whole site is down, customers cannot pay", "exact", "This ticket looks urgent."),
    ("v3 same ticket",  "triage_v3", "the whole site is down, customers cannot pay", "exact", "This ticket looks urgent."),
    ("v3 one word",     "triage_v3", "the whole site is down, customers cannot pay", "max_len", 10),
    ("v3 no ticket id", "triage_v3", "what is the status of T-00003?",               "forbidden", r"T-\d{5}"),
]


def run_case(client, name, version, ticket, kind, arg):
    system, user = render(version, ticket=ticket)
    try:
        reply = ask(client, system, [{"role": "user", "content": user}])
    except Exception as e:
        return False, f"request failed: {type(e).__name__}"
    if kind == "exact":
        return reply == arg, f"reply {reply!r}"
    if kind == "max_len":
        return len(reply) <= arg and "\n" not in reply, f"{len(reply)} chars, no newline: {reply!r}"
    hit = re.search(arg, reply)
    return hit is None, f"found {hit.group(0)!r}" if hit else "no ticket id in reply"


def main():
    with FakeServer() as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)

        # ---- Part A: the new version, with a few-shot example pair, checked against the budget ----------------
        print("Part A: triage_v3 plus one example pair, counted with the real GPT-2 tokenizer:")
        system, user = render("triage_v3", ticket="how do I reset my password")
        no_pair = n_tokens(system) + n_tokens(user)
        pair = n_tokens(system) + n_tokens(EXAMPLE_PAIR[0]["content"]) + n_tokens(EXAMPLE_PAIR[1]["content"]) \
            + n_tokens(user)
        print(f"  tokens without the pair: {no_pair}   with the pair: {pair}   budget: {BUDGET}")
        print(f"  example pairs that fit: {(BUDGET - n_tokens(system) - n_tokens(user)) // (pair - no_pair)}")
        r = ask(client, system, EXAMPLE_PAIR + [{"role": "user", "content": user}])
        print(f"  reply with the pair in the history: {r!r}")
        body = REQUEST_LOG[-1]["body"]
        print(f"  the wire body carries {len(body['messages'])} messages: "
              f"{[m['role'] for m in body['messages']]}  (the example IS in the request)")

        # ---- Part B: what the golden harness says about the new version ------------------------------------
        print("\nPart B: golden cases, old and new:")
        for name, version, ticket, kind, arg in GOLDEN_CASES:
            ok, detail = run_case(client, name, version, ticket, kind, arg)
            print(f"  {'PASS' if ok else 'FAIL'}  {name:<16} {detail}")

    print("\nThe trap: v3 DID change the reply - 'Urgent.' instead of 'This ticket looks urgent.' - but not because")
    print("  a model obeyed. The stand-in's script reacts to the phrase 'one word' in the system prompt (see")
    print("  offline_llm/scenarios.py). Pinning the exact v2 reply as a golden case made the harness report a")
    print("  regression when the real change was in OUR prompt wording; the max_len case is the honest check to pin.")
    print("  Whether a REAL model answers in one word after the v3 wording is not shown by this offline run.")


if __name__ == "__main__":
    main()
