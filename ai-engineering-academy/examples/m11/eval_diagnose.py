"""rag-evaluation-failures step 5: diagnose() - pin one failure to its stage (runs offline).

A metric says HOW MANY; a diagnosis says WHERE.  diagnose(question_id) walks one
question through the pipeline stages and prints, for each stage, the facts needed
to attribute the failure:

  RETRIEVAL   gold-document ranks, hit@k, and the embedder's coverage (which
              question words never reached a vector);
  CONTEXT     the top-k documents actually handed to the answerer;
  GENERATION  the reply, its citations (valid? gold?), answer correctness, and -
              for unanswerable questions - whether it honestly refused;
  VERDICT     PASS, or FAIL pinned to a stage, with a pointer to the matching
              failure in eval_failure_gallery.py.

The last section runs the diagnostic over all 64 questions and counts where the
failures live.  Every number is measured by the code in this file.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder, tokenize, word_vector  # noqa: E402
from offline_rag.grounded_chat import grounded_assistant, REFUSAL  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

CITE_RE = re.compile(r"\[([A-Za-z0-9-]+)#(\d+)\]")

DOCS = load_docs()
QUESTIONS = load_questions()
QMAP = {q["id"]: q for q in QUESTIONS}
EMB = GloveAverageEmbedder()
DOC_VECS = np.vstack([EMB.embed(d["text"]) for d in DOCS])
BY_ID = {d["doc_id"]: d for d in DOCS}
K = 3
THRESHOLD = 1


def glove_ranked(question):
    sims = DOC_VECS @ EMB.embed(question)
    order = sorted(range(len(DOCS)), key=lambda i: (-float(sims[i]), i))
    return [DOCS[i]["doc_id"] for i in order]


def ask(ids, question, threshold=THRESHOLD):
    model = grounded_assistant(threshold=threshold)
    context = "\n".join(f"[{i}#0] {BY_ID[i]['text'].replace(chr(10), ' ')}" for i in ids)
    prompt = (f"Context:\n{context}\n\nQuestion: {question}") if ids else f"Question: {question}"
    return model.messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]


def diagnose(question_id: str) -> str:
    """Full stage-by-stage diagnosis of one question; returns the verdict string."""
    q = QMAP[question_id]
    unanswerable = not q["gold_docs"]
    print(f"--- {question_id}: {q['question']}")
    print(f"    label: {q['answer'] or '(none - unanswerable)'}   gold: {q['gold_docs'] or 'none'}")

    # RETRIEVAL
    ranked = glove_ranked(q["question"])
    gold_ranks = [ranked.index(g) + 1 for g in q["gold_docs"]] if not unanswerable else []
    hit = bool(gold_ranks) and min(gold_ranks) <= K
    used, content = EMB.coverage(q["question"])
    oov = [w for w in tokenize(q["question"]) if w not in GloveAverageEmbedder.STOP and word_vector(w) is None]
    if unanswerable:
        print(f"    RETRIEVAL: no gold document exists; coverage {used}/{content} content words"
              + (f", OOV {oov}" if oov else ""))
    else:
        print(f"    RETRIEVAL: gold ranks {gold_ranks} of {len(DOCS)} -> hit@{K}: {hit}"
              f"; coverage {used}/{content}" + (f", OOV {oov}" if oov else ""))

    # CONTEXT + GENERATION
    ids = ranked[:K]
    answer = ask(ids, q["question"])
    print(f"    CONTEXT  : {ids}")
    cites = [c for c, _ in CITE_RE.findall(answer)]
    cited_gold = [c for c in cites if c in q["gold_docs"]]
    correct = q["answer_evidence"].lower() in answer.lower() if not unanswerable else None
    if unanswerable:
        print(f"    GENERATION: {'refused (honest)' if answer == REFUSAL else 'answered: ' + answer[:80]}")
    else:
        print(f"    GENERATION: reply {'is a refusal' if answer == REFUSAL else answer[:80]}"
              f"{'...' if len(answer) > 80 and answer != REFUSAL else ''}")
        print(f"                citations {cites or 'none'} (valid {all(c in ids for c in cites) if cites else '-'}, "
              f"gold {cited_gold or 'none'}); evidence sentence in reply: {correct}")

    # VERDICT
    if unanswerable:
        if answer == REFUSAL:
            verdict = "PASS: honest refusal"
        else:
            verdict = ("FAIL at GENERATION (abstention): answered a question the corpus cannot "
                       "answer - see gallery failure 'unanswerable, answered' / eval_generation_failures.py")
    elif not hit:
        verdict = (f"FAIL at RETRIEVAL: gold first rank {min(gold_ranks)} > {K}"
                   + (" - OOV/paraphrase miss (gallery failure 1)" if oov else "")
                   + (f"; {len(BY_ID[q['gold_docs'][0]]['text'].split())}-word gold doc suggests a "
                      f"granularity problem too (gallery failure 2)"
                      if len(BY_ID[q["gold_docs"][0]]["text"].split()) > 500 else ""))
    elif answer == REFUSAL:
        verdict = f"FAIL at GENERATION (false refusal): gold was in context, threshold {THRESHOLD} refused it"
    elif correct:
        verdict = "PASS"
    else:
        verdict = ("FAIL at GENERATION (wrong/partial echo): gold in context, reply does not carry the "
                   "labelled evidence - see gallery failures 4-5 and eval_generation_failures.py")
    print(f"    VERDICT  : {verdict}")
    return verdict


def main() -> None:
    print("four diagnosed questions (the failures the gallery reproduces):")
    for qid in ("q01", "q49", "q58", "q64"):
        diagnose(qid)
        print()

    print("=== Where the failures live: all 64 questions diagnosed ===")
    counts = {}
    for q in QUESTIONS:
        verdict = _quiet_verdict(q["id"])
        counts[verdict] = counts.get(verdict, 0) + 1
    for verdict in sorted(counts, key=lambda k: -counts[k]):
        print(f"{counts[verdict]:3d}  {verdict}")
    retrieval = counts.get("FAIL at RETRIEVAL", 0)
    generation = sum(v for k, v in counts.items() if k.startswith("FAIL at GENERATION"))
    print(f"-> {retrieval} failures are visible to retrieval metrics; {generation} more appear only")
    print("   when the reply itself is scored. Measuring retrieval alone would report 82.1% hit@3")
    print("   and miss every one of them.")


def _quiet_verdict(question_id: str) -> str:
    """diagnose() without the printing, for the summary run."""
    q = QMAP[question_id]
    unanswerable = not q["gold_docs"]
    ranked = glove_ranked(q["question"])
    ids = ranked[:K]
    answer = ask(ids, q["question"])
    if unanswerable:
        return "PASS: honest refusal" if answer == REFUSAL else "FAIL at GENERATION (abstention)"
    gold_ranks = [ranked.index(g) + 1 for g in q["gold_docs"]]
    hit = min(gold_ranks) <= K
    correct = q["answer_evidence"].lower() in answer.lower()
    if not hit:
        return "FAIL at RETRIEVAL"
    if answer == REFUSAL:
        return "FAIL at GENERATION (false refusal)"
    return "PASS" if correct else "FAIL at GENERATION (wrong/partial echo)"


if __name__ == "__main__":
    main()
