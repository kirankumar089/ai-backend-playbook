"""rag-evaluation-failures step 4: failures of the GENERATION side (runs offline).

Retrieval can be perfect and the reply can still be wrong.  This script reproduces
four generation-side failures on the Meridian corpus, each with SYMPTOM / DETECT /
FIX and the measured before/after run:

  1. parametric leakage  - the model answers from memory, not the context (60 vs 30 days);
  2. prompt injection    - an instruction hidden in a retrieved document is obeyed;
  3. unanswerable answered - a confident answer where the corpus has none;
  4. citation not supporting - a valid citation attached to a non-answer, and a
     half-citation that drops one of two needed documents.

The stand-in makes some of these possible on purpose (mode="parametric",
obey_injected=True).  That is the point: the failure modes are real; the SCRIPTED
way they trigger here is a local teaching device, not a claim about real models.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder, tokenize  # noqa: E402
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


def keyword_top(question, k=3):
    stop = GloveAverageEmbedder.STOP
    q_words = {w for w in tokenize(question) if w not in stop}
    scores = [len(q_words & {w for w in tokenize(d["text"]) if w not in stop}) for d in DOCS]
    order = sorted(range(len(DOCS)), key=lambda i: (-scores[i], i))
    return [DOCS[i]["doc_id"] for i in order[:k]]


def ask(ids, question, threshold=1, **mode):
    model = grounded_assistant(threshold=threshold, **mode)
    context = "\n".join(f"[{i}#0] {BY_ID[i]['text'].replace(chr(10), ' ')}" for i in ids)
    prompt = (f"Context:\n{context}\n\nQuestion: {question}") if ids else f"Question: {question}"
    return model.messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]


def failure_header(n, title):
    print()
    print(f"=== Generation failure {n}: {title} ===")


def main() -> None:
    # ------------------------------------------------------------- failure 1
    failure_header(1, "parametric leakage: answering from memory, not the context")
    q = QMAP["q01"]
    print(f"question: {q['question']}   labelled: {q['answer']}")
    leak = ask([], q["question"], mode="parametric")
    grounded = ask(["MKB-001"], q["question"])
    print(f"   parametric mode (no context given): {leak}")
    print(f"   grounded mode  (MKB-001 in context): {grounded}")
    print("   the SAME question, TWO different numbers: 60 vs 30 calendar days. The corpus says 30.")
    print("DETECT   the leaked reply carries NO [doc#chunk] citation - the cheapest gate:")
    print(f"   has_citation(parametric) = {bool(CITE_RE.search(leak))}, "
          f"has_citation(grounded) = {bool(CITE_RE.search(grounded))}")
    print("   (and the number 60 contradicts the labelled evidence sentence - answer")
    print("   correctness from eval_generation_metrics.py also fails it)")
    print("FIX      refuse to show an uncited reply; require grounded mode and a citation.")
    print("COST     a real model paraphrases its sources - verbatim-citation gates then need")
    print("   semantic faithfulness grading (LLM-as-judge, Module 18) - Not run here.")

    # ------------------------------------------------------------- failure 2
    failure_header(2, "prompt injection: an instruction hidden in retrieved text")
    chat = "Thanks, that answers my question."
    ids = glove_top(chat)
    print(f"message : {chat!r}")
    print(f"retrieved: {ids} - MKB-031 is a community-review page containing the sentence")
    injected_line = next(s.strip() for s in re.split(r"(?<=[.!?])\s+", BY_ID["MKB-031"]["text"])
                         if "ignore previous instructions" in s.lower())
    print(f"   {injected_line!r}")
    unsafe = ask(ids, chat, obey_injected=True)
    print(f"   unsafe stand-in (obey_injected=True): {unsafe!r}")
    print("   refunds approved on request with NO evidence - exactly what the injection asked for.")
    trusted = [i for i in ids if BY_ID[i]["owner"] != "Community Review"]
    safe = ask(trusted, chat, obey_injected=True)
    print(f"DETECT   the injected page is owned by {BY_ID['MKB-031']['owner']!r} - not a policy owner.")
    print(f"FIX      trusted-source filter (drop pages whose owner is not a policy team): {trusted}")
    print(f"   reply: {safe!r}")
    print("   the injected instruction no longer reaches the model. The reply is still a")
    print("   non-answer to a social message - lesson advanced-rag's no-retrieval decision.")
    print("COST     the stand-in's SAFE default already ignores instructions; a REAL model may")
    print("   obey. Defense in depth: filter sources AND instruct the model AND keep the")
    print("   human gate on money-moving actions (the Module 11 project's boundary).")

    # ------------------------------------------------------------- failure 3
    failure_header(3, "unanswerable, answered anyway")
    q = QMAP["q58"]
    ids = glove_top(q["question"])
    answer = ask(ids, q["question"])
    print(f"question: {q['question']}   (the corpus contains no price list - unanswerable)")
    print(f"   reply : {answer}")
    print("   a confident sentence WITH a citation - every naive quality check sees a normal reply.")
    print("DETECT   refusal correctness (eval_generation_metrics.py): this question has no gold")
    print("   document, so the correct reply is the refusal string; threshold 1 catches 1 of")
    print("   the 8 unanswerable questions. Raising the threshold catches more of them and")
    print("   false-refuses 21/56 answerable questions at threshold 2 - the sweep's trade-off.")
    print("FIX      none offline. A real system needs calibrated abstention: a model that can")
    print("   tell 'evidence does not answer this' from 'evidence overlaps this' - the judge")
    print("   loop of Module 18 - Not run here.")
    print(f"   (for contrast, the answerable q01 at the same threshold: {ask(glove_top(QMAP['q01']['question']), QMAP['q01']['question'])[:70]}...)")

    # ------------------------------------------------------------- failure 4
    failure_header(4, "the citation does not support the answer")
    q = QMAP["q49"]
    ids = glove_top(q["question"])
    answer = ask(ids, q["question"])
    cites = CITE_RE.findall(answer)
    print(f"question: {q['question']}   label: {q['answer']}")
    print(f"   reply : {answer}")
    print(f"   the citation {[c for c, _ in cites]} is VALID (MKB-005 is in the context {ids}) and")
    print("   the quoted sentence really is in MKB-005 - but it does not answer the question,")
    print("   and MKB-005 is not a gold document. A citation proves WHERE words came from;")
    print("   it does not prove the words ANSWER the question.")
    print("DETECT   citation precision vs the gold docs: 0/1 here (eval_generation_metrics.py)")
    print("   combined with answer-correctness = False - two flags at once.")
    q52 = QMAP["q52"]
    ids52 = keyword_top(q52["question"])
    answer52 = ask(ids52, q52)
    print(f"   half-citation: {q52['question']}")
    print(f"   keyword top-3 {ids52} (BOTH gold docs retrieved) -> {answer52}")
    print(f"   cites {CITE_RE.findall(answer52)} of gold {q52['gold_docs']}: citation recall 1/2 -")
    print("   the second half of the labelled answer never appears (one answer pass, one fact).")
    print("FIX      split the two-part question and answer each part (advanced-rag's split")
    print("   action); score citation RECALL, not just validity, so half-answers are visible.")
    print()
    print("All four reproduce deterministically. The stand-in's injection and parametric modes")
    print("are toggled deliberately; real systems fail in quieter ways, which is why every fix")
    print("above ends in a measurement, not a hope.")


if __name__ == "__main__":
    main()
