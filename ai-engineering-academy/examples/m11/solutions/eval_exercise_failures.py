"""Reference solution for the rag-evaluation-failures exercise: score every reply, then diagnose one.

The exercise: turn the five generation proxies from eval_generation_metrics.py into a
per-question failure report over all 64 questions, pick one question the report flags,
and run eval_diagnose.diagnose on it to pin the failure to a stage.

Run it from examples/m11:
    python solutions/eval_exercise_failures.py
It imports the lesson's modules - the proxies and the diagnostic are the reuse
points, which is the exercise's point.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # examples/m11, so the lesson modules import

from eval_diagnose import diagnose, glove_ranked, ask  # noqa: E402
from eval_generation_metrics import score_reply  # noqa: E402
from offline_rag.kb_loader import load_questions  # noqa: E402
from offline_rag.grounded_chat import REFUSAL  # noqa: E402


def main() -> None:
    questions = load_questions()
    flags = {
        "answer-correct": [],
        "citation-recall<1": [],
        "refusal-correct": [],
        "faithfulness": [],
    }
    for q in questions:
        ids = glove_ranked(q["question"])[:3]
        answer = ask(ids, q["question"])
        s = score_reply(q, ids, answer)
        if q["gold_docs"]:
            if answer == REFUSAL:
                flags["refusal-correct"].append(q["id"])       # false refusal
            elif not s["correct"]:
                flags["answer-correct"].append(q["id"])
            if s["cites"] and s["recall"] is not None and s["recall"] < 1.0:
                flags["citation-recall<1"].append(q["id"])
        else:
            if answer != REFUSAL:
                flags["refusal-correct"].append(q["id"])       # answered an unanswerable
        if s["faithful"] is False:
            flags["faithfulness"].append(q["id"])

    print("failure report over all 64 questions (crude proxies; every list is measurable):")
    for name, ids in flags.items():
        print(f"  {name:18s} {len(ids):3d}  {', '.join(ids) if len(ids) <= 12 else ', '.join(ids[:12]) + ', ...'}")

    print()
    print("pick one flagged question and diagnose it:")
    pick = "q58" if "q58" in flags["refusal-correct"] else sorted(flags["refusal-correct"])[0]
    verdict = diagnose(pick)
    print()
    print(f"the report said 'answered an unanswerable question'; the diagnosis says: {verdict}")
    print("-> the report finds HOW MANY; the diagnosis finds WHERE. Both are needed, and both")
    print("   are deterministic - rerun them after any change and diff the lists.")


if __name__ == "__main__":
    main()
