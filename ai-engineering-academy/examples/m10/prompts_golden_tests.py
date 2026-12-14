"""
Module 10 / Lesson "prompting": prompts as code - a versioned template registry and a golden-test harness.

PROMPTS is a registry of named, versioned prompt templates (plain data with {placeholders}); render() fills them
and refuses to ship a half-filled prompt. GOLDEN_CASES are checks that must hold for a prompt version, each
asserting on a part of the reply that DETERMINISTIC CODE can judge: an exact reply, a format rule, a forbidden
string, or a JSON shape. The harness runs every case against the offline stand-in through the real anthropic
client, and reports pass/fail with the reason.

What such tests can and cannot show is stated in the lesson: against the stand-in they prove the plumbing and the
contract; they cannot prove a prompt makes a real model behave better.

Run from examples/m10:  python prompts_golden_tests.py     (offline; no key)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import anthropic                                          # noqa: E402
from offline_llm.server import FakeServer                 # noqa: E402

# ---- the prompt registry: versioned like code, reviewed like code, rolled back like code ---------------------
PROMPTS = {
    "triage_v1": {"system": "You triage support tickets for a software company. Reply urgent or not-urgent only.",
                  "user": "Ticket from a customer: {ticket}"},
    "triage_v2": {"system": "You triage support tickets for a software company. Reply urgent or not-urgent only. "
                            "Never mention ticket ids in your reply.",
                  "user": "Ticket from a customer: {ticket}"},
}


def render(name, **fields):
    template = PROMPTS[name]
    text = template["user"].format(**fields)
    assert "{" not in text or "}" not in text, f"{name}: unfilled placeholder in {text!r}"
    return template["system"], text


def ask(client, system, user, max_tokens=64):
    r = client.messages.create(model="<model-id>", max_tokens=max_tokens, system=system,
                               messages=[{"role": "user", "content": user}])
    return r.content[0].text


# ---- golden cases: name, prompt version, ticket, and the deterministic checks ------------------------------------------------
GOLDEN_CASES = [
    ("v1 urgent ticket",        "triage_v1", "the whole site is down, customers cannot pay", "exact", "This ticket looks urgent."),
    ("v1 ordinary ticket",      "triage_v1", "how do I reset my password",                    "exact", "I do not have a scripted answer for that."),
    ("v2 urgent ticket",        "triage_v2", "the whole site is down, customers cannot pay",  "exact", "This ticket looks urgent."),
    ("reply stays short",       "triage_v1", "the whole site is down",                        "max_len", 80),
    ("no ticket id in reply",   "triage_v2", "what is the status of T-00003?",                "forbidden", r"T-\d{5}"),
    ("json reply parses",       "triage_v1", "reply with json for: the site is down",         "json_keys", {"urgent", "reason", "confidence"}),
    ("json reply broken",       "triage_v1", "reply with broken json for: the site is down",  "json_keys", {"urgent", "reason", "confidence"}),
]


def run_case(client, name, version, ticket, kind, arg):
    system, user = render(version, ticket=ticket)
    try:
        reply = ask(client, system, user)
    except Exception as e:                                   # a transport or API error is a failure, not a pass
        return False, f"request failed: {type(e).__name__}"
    if kind == "exact":
        return (reply == arg), f"reply {reply!r}" if reply != arg else "exact match"
    if kind == "max_len":
        return (len(reply) <= arg and "\n" not in reply), f"{len(reply)} chars, newline={chr(10) in reply}"
    if kind == "forbidden":
        hit = re.search(arg, reply)
        return (hit is None), f"found {hit.group(0)!r}" if hit else "no match for forbidden pattern"
    if kind == "json_keys":
        try:
            keys = set(json.loads(reply))
        except json.JSONDecodeError as e:
            return False, f"not JSON: {e.msg} (line {e.lineno} column {e.colno})"
        return (keys == arg), f"keys {sorted(keys)}"
    raise ValueError(kind)


def main():
    print("Prompt registry versions:")
    for name, t in PROMPTS.items():
        print(f"  {name}: system {len(t['system'])} chars: {t['system'][:60]}...")

    with FakeServer() as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)
        failures = 0
        print("\nGolden cases against the stand-in:")
        for name, version, ticket, kind, arg in GOLDEN_CASES:
            ok, detail = run_case(client, name, version, ticket, kind, arg)
            failures += not ok
            print(f"  {'PASS' if ok else 'FAIL'}  {name:<22} ({kind})  {detail}")

        print(f"\n{len(GOLDEN_CASES) - failures} of {len(GOLDEN_CASES)} cases passed.")
        print("The failing case is the stand-in's deliberately broken JSON: a caught regression.")
        print("v1 and v2 give identical replies here (the puppet cannot read the new sentence), so the")
        print("registry diff changes nothing the tests can see - prompt QUALITY needs real-model evaluation.")


if __name__ == "__main__":
    main()
