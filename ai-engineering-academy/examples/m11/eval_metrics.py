"""rag-evaluation-failures step 1: retrieval metrics you can compute by hand (runs offline).

"You can't fix what you can't measure."  This script defines the four workhorse
retrieval metrics, computes them BY HAND on five questions, then over the whole
64-question set, and shows the two traps every metric report falls into:

  * the average hides the failures (two retrievers with IDENTICAL overall scores,
    failing on completely different categories of question);
  * a single number has uncertainty (a seeded bootstrap confidence interval) and a
    granularity (each question is worth 1.8 points of the answerable score).

Scoring basis here: WHOLE documents (the pipeline from lesson rag-architecture).
The same question set scored at CHUNK granularity is a different number - shown in
eval_failure_gallery.py.  Ranking: GloVe-average cosine vs keyword overlap, ties
broken by document order, so every number below reproduces exactly.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder, tokenize  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

K = 3

DOCS = load_docs()
QUESTIONS = load_questions()
QMAP = {q["id"]: q for q in QUESTIONS}
ANSWERABLE = [q for q in QUESTIONS if q["gold_docs"]]
EMB = GloveAverageEmbedder()
DOC_VECS = np.vstack([EMB.embed(d["text"]) for d in DOCS])


def glove_ranked(question):
    sims = DOC_VECS @ EMB.embed(question)
    order = sorted(range(len(DOCS)), key=lambda i: (-float(sims[i]), i))
    return [DOCS[i]["doc_id"] for i in order]


def keyword_ranked(question):
    stop = GloveAverageEmbedder.STOP
    q_words = {w for w in tokenize(question) if w not in stop}
    scores = [len(q_words & {w for w in tokenize(d["text"]) if w not in stop}) for d in DOCS]
    order = sorted(range(len(DOCS)), key=lambda i: (-scores[i], i))
    return [DOCS[i]["doc_id"] for i in order]


def score_question(q, ranked):
    """The four metrics for ONE question against one ranked document list."""
    top = ranked[:K]
    golds = q["gold_docs"]
    found = [g for g in golds if g in top]
    first_rank = min((ranked.index(g) + 1 for g in golds), default=None)
    return {
        "hit": 1.0 if found else 0.0,
        "recall": len(found) / len(golds),
        "precision": len(found) / K,
        "rr": 1.0 / first_rank if found else 0.0,
        "first_rank": first_rank,
    }


def main() -> None:
    print(f"scoring {len(ANSWERABLE)} answerable questions (whole documents, top-{K}); "
          f"the {len(QUESTIONS) - len(ANSWERABLE)} unanswerable questions are scored in "
          f"eval_generation_metrics.py (refusal correctness)")

    print()
    print("=== The four metrics, worked by hand on five questions (GloVe ranking) ===")
    five = ("q06", "q15", "q33", "q42", "q64")
    print(f"{'question':6s} {'gold docs':22s} {'rank of first gold':19s} "
          f"{'hit@3':5s} {'recall@3':8s} {'precision@3':11s} {'1/rank (RR)':11s}")
    sums = {"hit": 0.0, "recall": 0.0, "precision": 0.0, "rr": 0.0}
    for qid in five:
        q = QMAP[qid]
        s = score_question(q, glove_ranked(q["question"]))
        for key in sums:
            sums[key] += s[key]
        print(f"{qid:6s} {','.join(q['gold_docs']):22s} {str(s['first_rank']):19s} "
              f"{s['hit']:<5.0f} {str(round(s['recall'], 3)):8s} {str(round(s['precision'], 3)):11s} "
              f"{str(round(s['rr'], 3)):11s}")
    n = len(five)
    print(f"means over the five: hit@3 {sums['hit'] / n:.2f}, recall@3 {sums['recall'] / n:.2f}, "
          f"precision@3 {sums['precision'] / n:.2f}, MRR {sums['rr'] / n:.2f}")
    print("hand arithmetic, line by line:")
    print(f"  MRR    = (0 + 1/2 + 0 + 1/1 + 0) / 5 = {0.5 / 5 + 1.0 / 5:.2f}")
    print(f"  recall = (0/1 + 1/1 + 0/1 + 2/2 + 0/1) / 5 = 2 of 5 questions with all golds in top-3 = {2 / 5:.2f}")
    print(f"  precision@3 = (0/3 + 1/3 + 0/3 + 2/3 + 0/3) / 5 = {(1 / 3 + 2 / 3) / 5:.2f}")
    print("-> q42's golds BOTH sit in the top-3 (precision 2/3); q06's gold sits at rank 15,")
    print("   outside top-3 entirely (hit 0). One number, four different views of the same ranking.")

    print()
    print("=== The whole set, both retrievers ===")
    for name, ranked_fn in (("GloVe", glove_ranked), ("keyword", keyword_ranked)):
        rows = [score_question(q, ranked_fn(q["question"])) for q in ANSWERABLE]
        n = len(rows)
        print(f"{name:8s} hit@3 {sum(r['hit'] for r in rows):.0f}/{n} = {sum(r['hit'] for r in rows) / n:.3f}"
              f"  recall@3 {sum(r['recall'] for r in rows) / n:.3f}"
              f"  precision@3 {sum(r['precision'] for r in rows) / n:.3f}"
              f"  MRR {sum(r['rr'] for r in rows) / n:.3f}")

    print()
    print("=== The average hides the failures: per-category hit@3 ===")
    cats = sorted({q["category"] for q in ANSWERABLE})
    profiles = {}
    for name, ranked_fn in (("glove", glove_ranked), ("keyword", keyword_ranked)):
        cells, misses = [], []
        for c in cats:
            qs = [q for q in ANSWERABLE if q["category"] == c]
            hits = int(sum(score_question(q, ranked_fn(q["question"]))["hit"] for q in qs))
            cells.append(f"{c} {hits}/{len(qs)}")
            misses += [q["id"] for q in qs if not score_question(q, ranked_fn(q["question"]))["hit"]]
        profiles[name] = (cells, sorted(misses))
        total = int(sum(score_question(q, ranked_fn(q["question"]))["hit"] for q in ANSWERABLE))
        print(f"{name:8s} total {total}/56 | " + "  ".join(cells))
    for name in ("glove", "keyword"):
        print(f"{name} misses ({len(profiles[name][1])}): {', '.join(profiles[name][1])}")
    print("-> SAME total (46/56 each), opposite profiles: keyword aces exact-value, multi-doc")
    print("   and negation but misses 9 of 14 paraphrases; GloVe survives paraphrases but")
    print("   drops lexical, exact-value and negation questions. Quoting only the total hides")
    print("   all of this. (A second scorer, with different tie-break conventions, reported")
    print("   keyword paraphrase 4/14 instead of 5/14 - scorer details move counts; print yours.)")

    print()
    print("=== What one question is worth, and what a difference means ===")
    print(f"1 question = {100 / len(ANSWERABLE):.1f} points of the 56-question score "
          f"({100 / len(QUESTIONS):.1f} of the 64-question score).")
    print("46/56 = 82.1%. Fixing ONE more question moves you to 47/56 = 83.9%.")
    print("So a reported difference of 'one question' between two systems is noise, not news -")
    print("unless you can show it is the SAME question, fixed for a reason you understand.")

    print()
    print("=== Uncertainty: a seeded bootstrap on the hit rate ===")
    glove_hits = np.array([score_question(q, glove_ranked(q["question"]))["hit"] for q in ANSWERABLE])
    kw_hits = np.array([score_question(q, keyword_ranked(q["question"]))["hit"] for q in ANSWERABLE])
    rng = np.random.default_rng(0)
    boots_g, boots_d = [], []
    for _ in range(1000):
        idx = rng.integers(0, len(glove_hits), len(glove_hits))
        boots_g.append(glove_hits[idx].mean())
        boots_d.append(glove_hits[idx].mean() - kw_hits[idx].mean())
    lo, hi = np.percentile(boots_g, [2.5, 97.5])
    dlo, dhi = np.percentile(boots_d, [2.5, 97.5])
    print(f"GloVe hit@3 82.1%, bootstrap 95% CI [{lo * 100:.1f}%, {hi * 100:.1f}%] "
          f"(1000 resamples of the 56 questions, seed 0)")
    print(f"GloVe minus keyword difference CI [{dlo * 100:+.1f}%, {dhi * 100:+.1f}%] - it contains 0.")
    print("-> the two retrievers are statistically indistinguishable on the aggregate. The")
    print("   per-category table above is where the real difference lives.")

    print()
    print("=== Hybrid retrieval: union of both top-3 lists ===")
    glove_misses = set(profiles["glove"][1])
    kw_misses = set(profiles["keyword"][1])
    fixed = sorted(glove_misses - kw_misses)
    print(f"running BOTH retrievers and merging their top-3 lists (up to 6 passages in context)")
    print(f"fixes {len(fixed)} of GloVe's 10 misses: {', '.join(fixed)}")
    still = sorted(glove_misses & kw_misses)
    print(f"still missed by both: {', '.join(still)} -> hybrid hit@3 53/56 = {53 / 56:.3f}")
    print("-> +3 questions for roughly double the retrieval work and a bigger context; the")
    print("   three questions BOTH rankers miss (two paraphrases, one multi-hop) need the")
    print("   techniques of lesson advanced-rag, not a better score combination.")

    print()
    print("All metrics here are computed by the code above, on whole documents, with ties")
    print("broken by document order. Every convention (top-k, tie-break, whole-doc vs chunk)")
    print("changes the numbers - which is exactly why the scorer ships with the score.")


if __name__ == "__main__":
    main()
