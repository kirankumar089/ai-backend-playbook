"""Reference solution for the advanced-rag exercise: extend the graph with ONE new entity.

The exercise: the regex extractor in adv_graph_rag.py knows 12 features, and 34 of
the 56 answerable questions name no entity it knows.  Add ONE new feature pattern,
rebuild the graph, and measure what changed: edges added, build cost added, which
previously-unattempted questions the graph can now attempt, and whether the composed
answers are right.

The solution adds the 'invoice' entity (MKB-002 states "An invoice is due 15
calendar days after its issue date.", which the existing LIMIT_RE turns into an
invoice -limit-> edge).  Run it from examples/m11:
    python solutions/adv_exercise_advanced_rag.py
It imports the lesson's module rather than copying it - the extractor's data
structures are the extension point, which is the lesson's point.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # examples/, so adv_graph_rag imports

import adv_graph_rag as g  # noqa: E402  (the lesson's module: extractor, graph, answers)


def attempted(edges, questions):
    """Question ids the graph can attempt, and their composed answers."""
    out = {}
    for q in questions:
        if not q["gold_docs"]:
            continue
        answer = g.graph_answer(edges, q["question"])
        if answer is not None:
            out[q["id"]] = answer
    return out


def main() -> None:
    docs = g.load_docs()
    questions = g.load_questions()
    qmap = {q["id"]: q for q in questions}

    before_edges, before_ops = g.build_graph(docs)
    before = attempted(before_edges, questions)
    print(f"BEFORE: {len(g.FEATURE_PATTERNS)} features -> {len(before_edges)} edges, "
          f"{before_ops.applications} regex applications, {len(before)} answerable questions attempted")

    # --- the exercise's one-line extension ---------------------------------
    g.FEATURE_PATTERNS["invoice"] = re.compile(r"\binvoice\b", re.IGNORECASE)
    # ------------------------------------------------------------------------

    after_edges, after_ops = g.build_graph(docs)
    after = attempted(after_edges, questions)
    new_keys = set(after_edges) - set(before_edges)
    print(f"AFTER : {len(g.FEATURE_PATTERNS)} features -> {len(after_edges)} edges, "
          f"{after_ops.applications} regex applications, {len(after)} answerable questions attempted")
    print(f"edges added: {len(new_keys)}; build cost added: "
          f"{after_ops.applications - before_ops.applications} regex applications")

    gained = sorted(set(after) - set(before))
    print(f"questions the graph can now attempt: {gained or 'none'}")
    for qid in gained:
        q = qmap[qid]
        ok = q["answer_evidence"].lower()[:40] in after[qid].lower()
        print(f"   {qid} {q['question']}")
        print(f"      composed: {after[qid][:90]}{'...' if len(after[qid]) > 90 else ''}")
        print(f"      contains the gold evidence: {ok}")
        if qid == "q52":
            print("      note: that is HALF of the labelled answer - the declined-retry half names")
            print("            no known entity, so the graph cannot compose it. Same lesson.")

    # honesty check: did the new pattern break any question the graph used to answer?
    changed = [qid for qid in before if before[qid] != after.get(qid)]
    print(f"answers that changed on previously-attempted questions: {changed or 'none'}")
    for qid in changed:
        print(f"   {qid} before: {before[qid][:80]}")
        print(f"   {qid} after : {after.get(qid, '(no longer attempted)')[:80]}")
    print("-> one pattern extended coverage AND reused the existing limit-walk; the residual")
    print("   failures stay the same kind: entities the extractor still does not know.")


if __name__ == "__main__":
    main()
