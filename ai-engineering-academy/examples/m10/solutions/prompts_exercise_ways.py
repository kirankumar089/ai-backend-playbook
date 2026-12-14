"""
Reference solution for the genai-landscape exercise (Module 10).

Part 1  the same Way 3 call with a differently WORDED system prompt: what changes, and what does not.
Part 2  the reliability plumbing a real call needs: a timeout and a bounded retry, exercised against a port
        with nothing listening on it (connection refused - no network, no key).
Run from examples/m10:  python solutions/prompts_exercise_ways.py     (offline; no key)
"""
import socket
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `offline_llm` imports
sys.path.insert(0, str(HERE.parent.parent / "m01"))  # the real Module 1 script, unmodified
import rule_vs_learned as m01                                     # noqa: E402
import anthropic                                                  # noqa: E402
from offline_llm.server import FakeServer                         # noqa: E402

TRIAGE_SYSTEM = "You triage support tickets for a software company. Reply urgent or not-urgent only."
TERSE_SYSTEM = "You triage support tickets. Be terse."            # a wording change, same task


def free_closed_port():
    """Bind a port, then close it: connecting to it is refused immediately, deterministically, offline."""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def main():
    rows = m01.load()
    _, test_rows = m01.split(rows)

    with FakeServer() as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)

        # ---- part 1: change the wording, keep the task ---------------------------------------------------
        print("Part 1: same 200 test tickets, two system prompts that differ only in wording:\n")
        for label, system in [("A 'Reply urgent or not-urgent only.'", TRIAGE_SYSTEM),
                              ("B 'Be terse.'", TERSE_SYSTEM)]:
            replies = [client.messages.create(model="<model-id>", max_tokens=64, system=system,
                                              messages=[{"role": "user", "content": t}]).content[0].text
                       for t, _ in test_rows]
            counts = Counter(replies)
            out_tokens = sum(client.messages.create(model="<model-id>", max_tokens=64, system=system,
                                                    messages=[{"role": "user", "content": t}]).usage.output_tokens
                             for t, _ in test_rows[:20])           # first 20, to keep the output short
            urgent_share = sum("urgent" in r.lower() for r in replies)
            print(f"  {label}")
            print(f"    replies: {dict(counts)}")
            print(f"    replies containing 'urgent': {urgent_share} of {len(replies)}"
                  f"   output tokens over the first 20 calls: {out_tokens}")

        # ---- part 2: a timeout and a bounded retry against a dead port -----------------------------------
        print("\nPart 2: the same client pointed at a port with nothing listening (connection refused):")
        dead = f"http://127.0.0.1:{free_closed_port()}"
        for retries in (0, 2):
            c = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=dead,
                                    max_retries=retries, timeout=5.0)
            start = time.perf_counter()
            try:
                c.messages.create(model="<model-id>", max_tokens=64, system=TRIAGE_SYSTEM,
                                  messages=[{"role": "user", "content": "the site is down"}])
                print(f"  max_retries={retries}: unexpectedly succeeded")
            except Exception as e:
                elapsed = time.perf_counter() - start
                print(f"  max_retries={retries}: {type(e).__name__} after {elapsed:.2f}s "
                      f"({type(e).__name__} is what your retry wrapper must catch)")

    print("\nWhat the numbers above do NOT show: the stand-in's replies are scripted, so the two wordings give")
    print("  the same classification here for a scripted reason. On a real model, wording can change behaviour;")
    print("  measuring THAT is the evaluation work of Module 18, not something this offline run can decide.")


if __name__ == "__main__":
    main()
