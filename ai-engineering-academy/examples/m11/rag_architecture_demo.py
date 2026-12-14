"""An end-to-end offline RAG pipeline over the real Meridian corpus.

Retrieval is GloVe-average embeddings plus brute-force search (this module);
the answerer is the scripted grounded stand-in from offline_rag/grounded_chat.py,
reached through the real anthropic client pointed at a local FakeServer.
"""
from collections import namedtuple
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import anthropic
from offline_llm.server import FakeServer
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.grounded_chat import REFUSAL, grounded_assistant
from offline_rag.kb_loader import load_docs, load_questions

ROOT = Path(__file__).resolve().parents[2]
K = 3  # passages per question; a knob the failures below turn
MODEL = "fake-grounded-assistant"
SYSTEM = "Answer only from the supplied context. If it does not answer the question, say so. Cite the doc id in brackets."
Corpus = namedtuple("Corpus", "docs questions chunks embedder matrix")


def chunk_text(doc):
    """One chunk per document, whitespace collapsed (real chunking is m11/ingestion-chunking)."""
    return " ".join(doc["text"].split())


def load_corpus():
    docs = load_docs(ROOT)
    questions = {q["id"]: q for q in load_questions(ROOT)}
    chunks = [chunk_text(d) for d in docs]
    embedder = GloveAverageEmbedder()
    return Corpus(docs, questions, chunks, embedder, embedder.embed_many(chunks))


def retrieve(question, corpus, k=K):
    scores = corpus.matrix @ corpus.embedder.embed(question)
    order = np.argsort(scores)[::-1]
    return [(int(i), float(scores[int(i)])) for i in order[:k]], order


def build_prompt(question, corpus, retrieved):
    context = "\n".join(f"[{corpus.docs[i]['doc_id']}#1] {corpus.chunks[i]}" for i, _ in retrieved)
    return f"Context:\n{context}\nQuestion:\n{question}"


def ask(client, qid, corpus, k=K, show_prompt=True):
    question = corpus.questions[qid]["question"]
    retrieved, order = retrieve(question, corpus, k=k)
    prompt = build_prompt(question, corpus, retrieved)
    response = client.messages.create(model=MODEL, max_tokens=200, system=SYSTEM,
                                      messages=[{"role": "user", "content": prompt}])
    answer = response.content[0].text
    print(f"QUESTION ({qid}, k={k}): {question}")
    for rank, (i, score) in enumerate(retrieved, 1):
        doc = corpus.docs[i]
        print(f"  {rank}. [{doc['doc_id']}#1] score={score:.3f} version={doc['version']} last_updated={doc['last_updated']}")
    if show_prompt:
        print("PROMPT SENT (system + one user message):")
        print(f"system: {SYSTEM}")
        print(prompt)
    print(f"ANSWER: {answer}")
    print(f"api: model={response.model}; usage.input_tokens={response.usage.input_tokens}; refusal={answer == REFUSAL}")
    return retrieved, order, answer


def main():
    corpus = load_corpus()
    print(f"corpus: {len(corpus.docs)} Meridian documents, one chunk each, dim={corpus.embedder.dim}; server=local FakeServer via the real anthropic client")
    with FakeServer(model=grounded_assistant()) as server:
        client = anthropic.Anthropic(api_key="offline-stand-in", base_url=server.url)
        for qid in ("q01", "q03", "q31"):
            ask(client, qid, corpus)

        print("FAILURE A: the answer exists in the corpus but is not retrieved (paraphrase vocabulary gap)")
        q = corpus.questions["q19"]
        retrieved, order, answer = ask(client, "q19", corpus)
        gold = q["gold_docs"][0]
        gold_rank = next(int(r) for r, j in enumerate(order) if corpus.docs[int(j)]["doc_id"] == gold)
        print(f"  gold {gold} sits at rank {gold_rank + 1} (score {corpus.matrix[int(order[gold_rank])] @ corpus.embedder.embed(q['question']):.3f}); the answerer refuses.")
        print(f"  evidence that WAS in the corpus: {q['answer_evidence']}")
        print("  note: an unverified customer tip (MKB-031) ranks third; similarity ranks closeness, not trustworthiness (m11/hybrid-metadata)")
        retrieved4, _, answer4 = ask(client, "q19", corpus, k=4, show_prompt=False)
        print(f"  with k=4 the policy doc enters the context, yet the overlap-based answerer still picks a 'will' sentence from it; retrieved gold={any(corpus.docs[i]['doc_id'] == gold for i, _ in retrieved4)}")

        print("FAILURE B: retrieved context is ignored; the parametric mode answers from stale memory")
        with FakeServer(model=grounded_assistant(mode="parametric")) as stale_server:
            stale_client = anthropic.Anthropic(api_key="offline-stand-in", base_url=stale_server.url)
            retrieved_b, _, stale = ask(stale_client, "q31", corpus, show_prompt=False)
        context_has_30 = any("30 calendar days" in corpus.chunks[i] for i, _ in retrieved_b)
        print(f"  the retrieved context contains '30 calendar days': {context_has_30}; the stale answer contains '60 calendar days': {'60 calendar days' in stale}")

        print("FAILURE C: nothing relevant exists; scores look plausible but the answerer abstains")
        ask(client, "q56", corpus, show_prompt=False)
        print("  an unanswerable question still scores 0.781 at top-1, inside the answerable score range; a similarity cut-off cannot separate them (measured in m11/similarity-search)")
        with FakeServer(model=grounded_assistant(threshold=2)) as strict_server:
            strict_client = anthropic.Anthropic(api_key="offline-stand-in", base_url=strict_server.url)
            _, _, refused = ask(strict_client, "q01", corpus, show_prompt=False)
        print(f"  turning the stand-in's overlap threshold to 2 now refuses answerable q01 too ('request' vs 'requests', no stemming): refused={refused == REFUSAL}")

        print("FAILURE D: two documents answer differently; only header metadata exposes which is authoritative")
        q = corpus.questions["q42"]
        retrieved, _, answer = ask(client, "q42", corpus, k=2, show_prompt=False)
        for i, score in retrieved:
            doc = corpus.docs[i]
            units = [line.strip() for line in doc["text"].splitlines() if line.lstrip().startswith("| Basic")]
            units += [s.strip() for s in doc["text"].split(". ") if "Basic" in s]
            print(f"  {doc['doc_id']} version={doc['version']} last_updated={doc['last_updated']} score={score:.3f}: {units[0]}")
        print("  the 0.002 score gap cannot pick a policy; version and last_updated do (the archived doc even says so).")

    print("Stand-ins: GloVe-average embeddings and a scripted overlap answerer show pipeline mechanics, not production RAG quality.")


if __name__ == "__main__":
    main()
