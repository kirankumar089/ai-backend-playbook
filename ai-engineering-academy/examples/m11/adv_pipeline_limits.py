"""advanced-rag step 1: three failures of the fixed retrieve-once pipeline (runs offline).

The basic RAG pipeline from lesson rag-architecture is: embed the question, take the
top-k documents, stuff them into one prompt, answer once.  This script shows, on the
Meridian corpus, three questions that pipeline cannot answer well:

  1. a multi-document question - the answer needs facts from two different documents
     and one shared context can carry them, but a single answer pass may use only one;
  2. a "global" question about the whole corpus - no single document contains the
     answer, so top-k retrieval has nothing to find (this is the failure the GraphRAG
     paper opens with);
  3. questions where retrieving a fixed 3 documents is the wrong move - either too
     little (a multi-hop question whose facts sit in different documents) or a waste
     (a question that needs no retrieval at all).

Everything here is deterministic and offline.  Retrieval is the GloVe-average stand-in
(a bag of word vectors, not a real embedding model) and the answerer is the scripted
grounded stand-in (a word-overlap rule, not a language model).  The numbers show that
the CODE and the FAILURE MODES are real on this corpus; they say nothing about
production embedding models or language models.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder, tokenize  # noqa: E402
from offline_rag.grounded_chat import grounded_assistant  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

K = 3  # the fixed pipeline always fetches exactly K documents (the "fixed number" Self-RAG criticises)


def rank_glove(emb: GloveAverageEmbedder, doc_vecs: np.ndarray, question: str, k: int):
    """Top-k documents by cosine similarity, best first, ties broken by document order."""
    sims = doc_vecs @ emb.embed(question)
    order = sorted(range(len(DOCS)), key=lambda i: (-float(sims[i]), i))
    return [(DOCS[i]["doc_id"], float(sims[i])) for i in order[:k]], sims


def rank_keyword(question: str, k: int):
    """Top-k documents by plain keyword overlap: how many distinct content words are shared.

    The same idea lesson similarity-search builds by hand; kept here so the script is
    self-contained.  Ties break by document order, so the ranking is deterministic.
    """
    stop = GloveAverageEmbedder.STOP
    q_words = {w for w in tokenize(question) if w not in stop}
    scores = [len(q_words & {w for w in tokenize(d["text"]) if w not in stop}) for d in DOCS]
    order = sorted(range(len(DOCS)), key=lambda i: (-scores[i], i))
    return [(DOCS[i]["doc_id"], float(scores[i])) for i in order[:k]]


def build_context(ranked):
    """Flatten each document to one line, as the grounded stand-in's prompt contract needs."""
    by_id = {d["doc_id"]: d for d in DOCS}
    return [(doc_id, by_id[doc_id]["text"].replace("\n", " ")) for doc_id, _ in ranked]


def ask(passages, question, **mode):
    """One call to the scripted grounded answerer: context lines '[doc#0] text', then the question."""
    model = grounded_assistant(**mode)
    prompt = ("Context:\n" + "\n".join(f"[{c}#0] {t}" for c, t in passages)
              + "\n\nQuestion: " + question)
    reply = model.messages_create(messages=[{"role": "user", "content": prompt}])
    return reply["content"][0]["text"]


DOCS = load_docs()
QUESTIONS = load_questions()
QMAP = {q["id"]: q for q in QUESTIONS}


def main() -> None:
    emb = GloveAverageEmbedder()
    doc_vecs = np.vstack([emb.embed(d["text"]) for d in DOCS])
    print(f"corpus: {len(DOCS)} documents, {sum(len(d['text'].split()) for d in DOCS)} words")
    print(f"question set: {len(QUESTIONS)} questions, "
          f"{sum(1 for q in QUESTIONS if q['gold_docs'])} answerable, "
          f"{sum(1 for q in QUESTIONS if not q['gold_docs'])} unanswerable")

    print()
    print("=== Failure 1: a multi-document question (q52) ===")
    q = QMAP["q52"]
    print(f"question : {q['question']}")
    print(f"labelled answer needs BOTH facts: {q['answer']}")
    print(f"gold documents: {q['gold_docs']}")
    for k in (1, 3):
        ranked, _ = rank_glove(emb, doc_vecs, q["question"], k)
        ids = [doc_id for doc_id, _ in ranked]
        print(f"GloVe top-{k} retrieved: {ids}  (gold present: {[g for g in q['gold_docs'] if g in ids]})")
    kw_ranked = rank_keyword(q["question"], 3)
    kw_ids = [doc_id for doc_id, _ in kw_ranked]
    print(f"keyword top-3 retrieved: {kw_ids}  (gold present: {[g for g in q['gold_docs'] if g in kw_ids]})")
    print(f"answer with BOTH gold documents in context: {ask(build_context(kw_ranked), q['question'])}")
    print("-> even with both gold documents in context, the answer uses only ONE fact:")
    print("   the declined-retry half of the labelled answer never appears, because one")
    print("   answer pass emits one sentence. The pipeline retrieved twice; it never ANSWERED twice.")

    print()
    print("=== Failure 2: a global question over the whole corpus ===")
    global_q = "What are the main themes across all our policies?"
    ranked, sims = rank_glove(emb, doc_vecs, global_q, K)
    print(f"question: {global_q}")
    print("top-3 retrieved:", [(d, round(s, 4)) for d, s in ranked])
    print("answer   :", ask(build_context(ranked), global_q))
    print("-> no document contains 'the main themes'; top-k retrieval has nothing to")
    print("   retrieve, and the grounded answerer correctly refuses. Answering this needs")
    print("   summarisation over MANY documents, not selection of a few.")

    print()
    print("=== Failure 3a: too little retrieval - a multi-hop question (q49) ===")
    q = QMAP["q49"]
    print(f"question: {q['question']}")
    print(f"labelled answer: {q['answer']}")
    ranked, _ = rank_glove(emb, doc_vecs, q["question"], K)
    ids = [doc_id for doc_id, _ in ranked]
    print(f"top-{K} retrieved: {ids}  (gold present: {[g for g in q['gold_docs'] if g in ids]})")
    print("answer   :", ask(build_context(ranked), q["question"]))
    print("-> the answer is wrong AND cites the archived 2025 seat policy (MKB-005).")
    used, content = emb.coverage(q["question"])
    print(f"   embedder coverage: {used} of {content} content words reached a vector; "
          f"'saml' is not in the 70,000-word vocabulary, so the ONE distinctive word is dropped.")

    print()
    print("=== Failure 3b: no retrieval needed - a closing remark ===")
    chat_q = "Thanks, that answers my question."
    ranked, _ = rank_glove(emb, doc_vecs, chat_q, K)
    print(f"question: {chat_q}")
    print("top-3 retrieved (wasted work):", [d for d, _ in ranked])
    print("answer   :", ask(build_context(ranked), chat_q))
    print("-> the pipeline pays for retrieval and gets a nonsense sentence; the right")
    print("   move is to answer without retrieval at all.")

    print()
    print("=== What the fixed pipeline spends, question by question ===")
    n_unanswerable = sum(1 for q in QUESTIONS if not q["gold_docs"])
    misses = []
    for q in QUESTIONS:
        if not q["gold_docs"]:
            continue
        ranked, _ = rank_glove(emb, doc_vecs, q["question"], K)
        ids = [doc_id for doc_id, _ in ranked]
        if not any(g in ids for g in q["gold_docs"]):
            misses.append(q["id"])
    print(f"fixed pipeline: {len(QUESTIONS)} questions x {K} passages = {len(QUESTIONS) * K} passage fetches,")
    print(f"of which the {n_unanswerable} unanswerable questions waste {n_unanswerable * K} fetches")
    print(f"(retrieval cannot prove a question unanswerable - it fetches anyway).")
    print(f"answerable questions whose top-{K} missed every gold document: {len(misses)} -> {', '.join(misses)}")
    print()
    print("All numbers above are measured on the synthetic Meridian corpus with the")
    print("GloVe-average stand-in; they demonstrate the failure modes, not production quality.")


if __name__ == "__main__":
    main()
