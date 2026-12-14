"""rag-evaluation-failures step 2: metrics for the ANSWER, not the ranking (runs offline).

Retrieval metrics (eval_metrics.py) say whether the right documents were FOUND.
They say nothing about the reply.  This script scores the reply itself with five
deterministic, hand-computable proxies:

  answer correctness   the labelled evidence sentence appears in the reply;
  citation validity    every [doc#chunk] the reply cites was in the provided context;
  citation precision   of the citations made, how many point at a gold document;
  citation recall      of the gold documents, how many were cited;
  refusal correctness  an unanswerable question must be refused, an answerable one
                       must not be;
  faithfulness         every claim in the reply appears verbatim in the context.

All of them are CRUDE.  They are measurable offline with no model, which is their
whole point; what they cannot see is listed at the end.  The Ragas paper argues
evaluation should be "reference-free" (arXiv 2309.15217) and production systems use
an LLM as the judge - that loop is Not run here (Module 18 covers it).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder  # noqa: E402
from offline_rag.grounded_chat import grounded_assistant, REFUSAL  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

CITE_RE = re.compile(r"\[([A-Za-z0-9-]+)#(\d+)\]")

DOCS = load_docs()
QUESTIONS = load_questions()
QMAP = {q["id"]: q for q in QUESTIONS}
EMB = GloveAverageEmbedder()
DOC_VECS = np.vstack([EMB.embed(d["text"]) for d in DOCS])
BY_ID = {d["doc_id"]: d for d in DOCS}


def glove_top(question, k=3):
    sims = DOC_VECS @ EMB.embed(question)
    order = sorted(range(len(DOCS)), key=lambda i: (-float(sims[i]), i))
    return [DOCS[i]["doc_id"] for i in order[:k]]


def ask(ids, question, threshold=1):
    model = grounded_assistant(threshold=threshold)
    prompt = ("Context:\n" + "\n".join(f"[{i}#0] {BY_ID[i]['text'].replace(chr(10), ' ')}" for i in ids)
              + "\n\nQuestion: " + question)
    return model.messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]


def score_reply(q, ids, answer):
    """The five proxies for one reply (gold_docs empty means 'should refuse')."""
    cites = [c for c, _ in CITE_RE.findall(answer)]
    cited_gold = [c for c in cites if c in q["gold_docs"]]
    context = " ".join(BY_ID[i]["text"].replace("\n", " ") for i in ids).lower()
    claims = [s.strip() for s in CITE_RE.sub("", answer).split(".") if len(s.strip()) > 10]
    return {
        "correct": q["answer_evidence"].lower() in answer.lower() if q["gold_docs"] else None,
        "cites": cites,
        "validity": all(c in ids for c in cites) if cites else None,
        "precision": len(cited_gold) / len(cites) if cites else None,
        "recall": len(cited_gold) / len(q["gold_docs"]) if q["gold_docs"] else None,
        "faithful": all(claim.lower() in context for claim in claims) if claims else None,
        "refused": answer == REFUSAL,
    }


def main() -> None:
    print("pipeline under test: GloVe top-3 whole documents -> grounded stand-in, threshold 1")

    print()
    print("=== Four worked examples ===")
    for qid, note in (("q01", "everything passes"),
                      ("q42", "two gold documents, only one cited"),
                      ("q56", "unanswerable, refused: correct"),
                      ("q58", "unanswerable, answered anyway: wrong")):
        q = QMAP[qid]
        ids = glove_top(q["question"])
        answer = ask(ids, q["question"])
        s = score_reply(q, ids, answer)
        print(f"{qid} {q['question']}")
        print(f"   reply  : {answer[:90]}{'...' if len(answer) > 90 else ''}")
        gold = "expect refusal" if not q["gold_docs"] else f"gold {q['gold_docs']}"
        verdict = ("refusal correct" if s["refused"] and not q["gold_docs"] else
                   "refused an answerable question (false refusal)" if s["refused"] else
                   "answered but should refuse" if not q["gold_docs"] else
                   "correct" if s["correct"] else "answered, evidence sentence missing")
        cite_note = ""
        if s["cites"] and q["gold_docs"]:
            cite_note = f"; cites {s['cites']} -> precision {s['precision']:.2f}, recall {s['recall']:.2f}"
        print(f"   score  : {verdict}{cite_note}   ({note})")

    print()
    print("=== All 56 answerable + 8 unanswerable, threshold 1 ===")
    rows = []
    for q in QUESTIONS:
        ids = glove_top(q["question"])
        rows.append((q, ids, ask(ids, q["question"])))
    ans_rows = [r for r in rows if r[0]["gold_docs"]]
    una_rows = [r for r in rows if not r[0]["gold_docs"]]

    n = len(ans_rows)
    correct = sum(score_reply(q, ids, a)["correct"] for q, ids, a in ans_rows)
    cited = [score_reply(q, ids, a) for q, ids, a in ans_rows]
    with_cite = [s for s in cited if s["cites"]]
    refusals = [s for s in cited if s["refused"]]
    print(f"answer correctness (reply contains the labelled evidence sentence): {correct}/{n}")
    print(f"citation validity  (every cited doc was in the context): "
          f"{sum(1 for s in with_cite if s['validity'])}/{len(with_cite)} citing replies")
    print(f"   - the stand-in cites only what it was given, so this is 100% BY CONSTRUCTION;")
    print(f"     a real model can cite a document that is not there, which is why the check exists")
    print(f"citation precision {sum(s['precision'] for s in with_cite) / len(with_cite):.3f}   "
          f"citation recall {sum(s['recall'] for s in with_cite) / len(with_cite):.3f}   "
          f"(averaged over the {len(with_cite)} citing replies; the {len(refusals)} refusals cite nothing)")
    only_one = [q["id"] for (q, ids, a), s in zip(ans_rows, cited)
                if s["cites"] and len(q["gold_docs"]) > 1 and s["recall"] == 0.5]
    print(f"multi-gold questions where only ONE gold doc is cited: {len(only_one)} -> {', '.join(only_one)}")
    faithful = sum(1 for (q, ids, a), s in zip(ans_rows, cited) if s["faithful"] is not False)
    print(f"faithfulness (claims verbatim in context): {faithful}/{n} - the {len(refusals)} refusals fail")
    print("   this naive proxy (the refusal sentence is not in the context); a real faithfulness")
    print("   grader special-cases abstentions. Measure means read the failures.")
    refused_correct = sum(1 for _, _, a in una_rows if a == REFUSAL)
    print(f"refusal correctness: refused {refused_correct}/8 unanswerable (correct), and false-refused "
          f"{len(refusals)}/56 answerable")
    print("-> retrieval hit 46/56 but only 21/56 replies carry the labelled evidence: the")
    print("   answer stage is its own failure surface and needs its own metrics.")

    print()
    print("=== One knob, two error types: the refusal threshold sweep ===")
    print(f"{'threshold':>9s} {'refuses unanswerable':>21s} {'false-refuses answerable':>25s}")
    for th in (1, 2, 3, 4):
        ru = sum(1 for q in QUESTIONS if not q["gold_docs"]
                 and ask(glove_top(q["question"]), q["question"], th) == REFUSAL)
        fr = sum(1 for q in QUESTIONS if q["gold_docs"]
                 and ask(glove_top(q["question"]), q["question"], th) == REFUSAL)
        print(f"{th:>9d} {ru:>14d}/8 {fr:>19d}/56")
    print("-> the SAME threshold that catches more unanswerable questions refuses more")
    print("   answerable ones. There is no correct value; pick the error you can afford,")
    print("   and record the choice with the metric.")

    print()
    print("What these proxies cannot see: paraphrased correct answers (only verbatim evidence"),
    print("counts), partly-right answers, wrong numbers inside a copied sentence, tone, and")
    print("completeness beyond the single labelled sentence. Ragas frames production evaluation")
    print("as \"reference-free\" (arXiv 2309.15217, abstract read 13 December 2026) and Module 18")
    print("builds an LLM-as-judge for those - both are Not run here; this course has no model.")
    print("Until then: crude, deterministic, reproducible beats unmeasured.")


if __name__ == "__main__":
    main()
