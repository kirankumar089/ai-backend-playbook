"""Reference solution: one more toy document with hand-checkable dots, plus a corpus paraphrase."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs

ROOT = Path(__file__).resolve().parents[3]


def toy_section():
    """Toy 3-number vectors: hand-calculate every dot before running (teaching coordinates, not learned)."""
    docs = [
        ("refund", np.array([1.0, 0.0, 0.0])),
        ("payment return", np.array([0.8, 0.2, 0.0])),
        ("invoice question", np.array([0.5, 0.5, 0.0])),
        ("password reset", np.array([0.0, 1.0, 0.0])),
        ("weather report", np.array([0.0, 0.0, 1.0])),
    ]
    query = np.array([0.9, 0.1, 0.0])
    print("TOY 3D with a fifth document added: dot products against query=[0.9, 0.1, 0.0]")
    for name, vec in docs:
        print(f"  {name:<16} {vec.tolist()} dot query = {float(query @ vec):.2f}")
    ranked = sorted(docs, key=lambda d: float(query @ d[1]), reverse=True)
    print("ranking: " + " > ".join(f"{n}({float(query @ v):.2f})" for n, v in ranked))
    print("the added 'invoice question' row lands between the originals; check each product by hand")


def paraphrase_section(embedder, docs):
    """A new paraphrase of labelled question q01, embedded and ranked against all 32 documents."""
    question = "How long after a charge can I still ask for my money back?"
    texts = [" ".join(d["text"].split()) for d in docs]
    vec = embedder.embed(question)
    scores = embedder.embed_many(texts) @ vec
    order = np.argsort(scores)[::-1]
    gold = next(i for i, d in enumerate(docs) if d["doc_id"] == "MKB-001")
    top3 = [(docs[int(i)]["doc_id"], round(float(scores[int(i)]), 3)) for i in order[:3]]
    print(f"corpus paraphrase (own wording of q01): {question!r}")
    print(f"  words_used={embedder.words_used(question)}; coverage={embedder.coverage(question)}")
    print(f"  top3: {top3}; gold MKB-001 rank: {int(np.where(order == gold)[0][0]) + 1} at {float(scores[gold]):.3f}")
    print("  the failure half: full coverage is not a hit; this paraphrase drops the topic word 'refund'")
    print("  and gold MKB-001 only reaches rank 12, so explain the miss instead of trusting the average")


def main():
    toy_section()
    embedder = GloveAverageEmbedder()
    paraphrase_section(embedder, load_docs(ROOT))


if __name__ == "__main__":
    main()
