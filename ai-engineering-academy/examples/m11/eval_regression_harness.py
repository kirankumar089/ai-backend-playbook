"""rag-evaluation-failures step 6: a regression harness for the whole pipeline (runs offline).

A one-off score tells you where you are; a HARNESS tells you whether today's change
broke yesterday's behaviour.  This script is a minimal, dependency-free harness:

  1. run the pipeline over all 64 questions and record one row per question
     (gold retrieved? reply correct? refused?);
  2. `--update-baseline` writes those rows to examples/m11/data/eval_baseline.json;
  3. every other run compares against the baseline and prints PER-QUESTION diffs:
     regressions (a question that used to pass and now fails) and improvements;
  4. exit code 1 if anything regressed, 0 otherwise - CI-friendly;
  5. `--variant k1` or `--variant th2` runs a deliberately changed pipeline
     (top-1 retrieval, or refusal threshold 2) to demonstrate a caught regression.

The baseline captures the exact stand-in behaviour, so it is stable forever after;
if the stand-in library ever changes, the harness is what tells you.  Module 18
reuses this records + diff + exit-code pattern for LLM-judged evals - Not run here.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder  # noqa: E402
from offline_rag.grounded_chat import grounded_assistant, REFUSAL  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

BASELINE = Path(__file__).resolve().parent / "data" / "eval_baseline.json"

DOCS = load_docs()
QUESTIONS = load_questions()
EMB = GloveAverageEmbedder()
DOC_VECS = np.vstack([EMB.embed(d["text"]) for d in DOCS])
BY_ID = {d["doc_id"]: d for d in DOCS}

VARIANTS = {"k1": (1, 1), "th2": (3, 2)}  # name -> (top-k, refusal threshold)


def glove_top(question, k):
    sims = DOC_VECS @ EMB.embed(question)
    order = sorted(range(len(DOCS)), key=lambda i: (-float(sims[i]), i))
    return [DOCS[i]["doc_id"] for i in order[:k]]


def ask(ids, question, threshold):
    model = grounded_assistant(threshold=threshold)
    context = "\n".join(f"[{i}#0] {BY_ID[i]['text'].replace(chr(10), ' ')}" for i in ids)
    prompt = (f"Context:\n{context}\n\nQuestion: {question}") if ids else f"Question: {question}"
    return model.messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]


def run_suite(k, threshold):
    """One row per question; `correct` means evidence-echo (answerable) or honest refusal."""
    records, hit = [], 0
    false_refusals = honest_refusals = 0
    for q in QUESTIONS:
        ids = glove_top(q["question"], k)
        answer = ask(ids, q["question"], threshold)
        if q["gold_docs"]:
            row_hit = any(g in ids for g in q["gold_docs"])
            row_correct = q["answer_evidence"].lower() in answer.lower()
            hit += row_hit
            false_refusals += answer == REFUSAL
        else:
            row_hit = None
            row_correct = answer == REFUSAL
            honest_refusals += answer == REFUSAL
        records.append({"id": q["id"], "hit": row_hit, "correct": row_correct})
    n_ans = sum(1 for q in QUESTIONS if q["gold_docs"])
    return {
        "k": k, "threshold": threshold,
        "records": records,
        "summary": {
            "hit": f"{hit}/{n_ans}",
            "correct": f"{sum(r['correct'] for r in records)}/{len(records)}",
            "false_refusals": false_refusals,
            "honest_refusals": honest_refusals,
        },
    }


def diff(baseline, current):
    """Per-question regressions and improvements between two suite runs."""
    base = {r["id"]: r for r in baseline["records"]}
    regressions, improvements = [], []
    for row in current["records"]:
        old = base[row["id"]]
        got_worse = (old["correct"] and not row["correct"]) or \
                    (old["hit"] and row["hit"] is not None and not row["hit"])
        got_better = (not old["correct"] and row["correct"])
        if got_worse:
            regressions.append((row["id"], old, row))
        elif got_better:
            improvements.append((row["id"], old, row))
    return regressions, improvements


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--update-baseline", action="store_true",
                        help="overwrite the baseline with the current pipeline's rows")
    parser.add_argument("--variant", choices=sorted(VARIANTS), default=None,
                        help="run a changed pipeline instead of the baseline configuration")
    args = parser.parse_args()

    k, threshold = VARIANTS[args.variant] if args.variant else (3, 1)
    label = f"top-{k} retrieval, refusal threshold {threshold}" + (f" [variant {args.variant}]" if args.variant else "")
    current = run_suite(k, threshold)
    print(f"run: {label}")
    print(f"summary: hit {current['summary']['hit']} answerable, reply-correct {current['summary']['correct']}, "
          f"false refusals {current['summary']['false_refusals']}, honest refusals {current['summary']['honest_refusals']}")

    if args.update_baseline:
        if args.variant:
            sys.exit("--update-baseline refuses to run with --variant (the baseline is the honest pipeline)")
        BASELINE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE.write_text(json.dumps(current, indent=1, sort_keys=True), encoding="utf-8")
        print(f"baseline written: data/{BASELINE.name} ({len(current['records'])} question rows)")
        return

    if not BASELINE.exists():
        sys.exit(f"no baseline at {BASELINE} - run: python {Path(__file__).name} --update-baseline")
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    print(f"baseline: top-{baseline['k']} retrieval, refusal threshold {baseline['threshold']}")
    regressions, improvements = diff(baseline, current)
    for qid, old, row in regressions:
        print(f"REGRESSION {qid}: correct {old['correct']} -> {row['correct']}, "
              f"hit {old['hit']} -> {row['hit']}")
    for qid, old, row in improvements:
        print(f"improvement {qid}: correct {old['correct']} -> {row['correct']}")
    if regressions:
        print(f"RESULT: {len(regressions)} question(s) regressed -> exit code 1")
        sys.exit(1)
    print(f"RESULT: no regressions ({len(improvements)} improved) -> exit code 0")


if __name__ == "__main__":
    main()
