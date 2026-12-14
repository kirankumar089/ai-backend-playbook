"""
Module 10 / Lesson "genai-landscape": one task, three ways, end to end.

Task: classify_urgency(ticket_text) -> "urgent" or "not urgent".
  way 1  the counting model from Module 1 Lesson 1 (train() counts words; score() adds weights)
  way 2  the keyword rule from that same lesson (five words a person chose)
  way 3  "ask the chat model": the REAL anthropic client library, pointed at the offline stand-in server
         (examples/offline_llm/server.py). The stand-in is a hand-written script, NOT a language model, so Way 3's
         numbers measure the script, not a model. The client code, the request shape and the output handling are real.

Run from examples/m10:  python prompts_landscape_three_ways.py     (offline; no key; the server is in-process)
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "m01"))          # the real Module 1 script, unmodified
sys.path.insert(0, str(HERE.parent))                  # so `offline_llm` imports
import rule_vs_learned as m01                         # noqa: E402
import anthropic                                      # noqa: E402
from offline_llm.server import FakeServer, REQUEST_LOG  # noqa: E402

# The system prompt Way 3 sends. It deliberately contains none of the words this stand-in's script keys on in a
# SYSTEM prompt ("terse", "friendly" - see scenarios.py), so the stand-in falls through to its default persona reply.
# (An earlier draft said "Answer with exactly one word: ..." and the stand-in's script, which reacts to the phrase
# "one word", switched replies for every ticket - a demonstration we keep for the prompting lesson.)
TRIAGE_SYSTEM = "You triage support tickets for a software company. Reply urgent or not-urgent only."


def classify_by_reply(reply_text):
    """The output handling a free-text reply forces on us: to act, ordinary code must map text to a decision.
    We use the same kind of keyword rule Way 2 uses, now applied to the model's words instead of the customer's."""
    return int("urgent" in reply_text.lower())


def main():
    rows = m01.load()
    _, test_rows = m01.split(rows)
    model = m01.train(m01.split(rows)[0])

    print(f"One task, {len(test_rows)} test tickets held back in Module 1 Lesson 1 "
          f"({sum(l for _, l in test_rows)} of them labelled urgent).\n")

    print("Way 1 and Way 2 (the same code Lesson 1 ran):")
    m01.evaluate("counting", lambda t: m01.learned_predict(t, model), test_rows)
    m01.evaluate("rule", m01.rule_predict, test_rows)

    # ---- Way 3: the real client library against the in-process stand-in server -------------------------------
    with FakeServer() as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)
        replies = []
        for text, _label in test_rows:
            r = client.messages.create(model="<model-id>", max_tokens=64, system=TRIAGE_SYSTEM,
                                       messages=[{"role": "user", "content": text}])
            replies.append(r.content[0].text)
        preds = {text: classify_by_reply(rep) for (text, _), rep in zip(test_rows, replies)}
        print("\nWay 3, 'ask the chat model' (the stand-in is a hand-written script, not a model):")
        m01.evaluate("ask-model", lambda t: preds[t], test_rows)

        print("\nWhat Way 3 actually received, reply by reply:")
        for text, n in Counter(replies).most_common():
            print(f"  {n:>3} x {text!r}")
        print("  A real model's replies would vary in wording; this script's do not.")

        print("\nThe request the client library sent for one ticket (as logged by the server):")
        body = REQUEST_LOG[0]["body"]
        print(json.dumps(body, indent=1)[:600])
        print("\nThe reply it parsed:")
        first = client.messages.create(model="<model-id>", max_tokens=64, system=TRIAGE_SYSTEM,
                                       messages=[{"role": "user", "content": "the whole site is down"}])
        print(f"  stop_reason={first.stop_reason}  text={first.content[0].text!r}  "
              f"usage: input_tokens={first.usage.input_tokens} output_tokens={first.usage.output_tokens}")

    print("\nEvery number above is from the synthetic tickets and, for Way 3, from a hand-written script.")
    print("Which way is best on real tickets is not decidable from here: that needs an evaluation set (Module 18).")


if __name__ == "__main__":
    main()
