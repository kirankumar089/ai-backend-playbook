"""Offline embedding demonstrations with real GloVe word vectors and toy vectors."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from offline_rag.embedders import GloveAverageEmbedder, cosine, tokenize, word_vector, vocabulary_size, _load
from offline_rag.kb_loader import load_docs, load_questions

ROOT = Path(__file__).resolve().parents[2]


def nearest_words(word, limit=5):
    vocab, matrix, index = _load()
    q = word_vector(word)
    q_norm = np.linalg.norm(q)
    row_norms = np.linalg.norm(matrix, axis=1)
    scores = (matrix @ q) / (row_norms * q_norm)
    scores[index[word]] = -np.inf
    ids = np.argsort(scores)[-limit:][::-1]
    return [(vocab[i], float(scores[i])) for i in ids]


def main():
    # Four deliberately tiny 3-number vectors; these are teaching coordinates, not learned embeddings.
    docs = [
        ("refund", np.array([1.0, 0.0, 0.0])),
        ("payment return", np.array([0.8, 0.2, 0.0])),
        ("password reset", np.array([0.0, 1.0, 0.0])),
        ("weather report", np.array([0.0, 0.0, 1.0])),
    ]
    query = np.array([0.9, 0.1, 0.0])
    print("TOY 3D: text is mapped to a point; nearest article by dot product")
    print("query=[0.9, 0.1, 0.0]")
    for name, vec in docs:
        print(f"  {name:<16} dot={float(query @ vec):.3f}")
    print("nearest=refund; coordinates are invented only to make geometry visible")

    embedder = GloveAverageEmbedder()
    print(f"GloVe stand-in: dimensions={embedder.dim}; vocabulary={vocabulary_size()}")
    for word in ("refund", "payment", "king", "queen", "dog"):
        print(f"nearest to {word}: " + ", ".join(f"{w}({s:.3f})" for w, s in nearest_words(word, 5)))
    pairs = [("king", "queen"), ("refund", "payment"), ("refund", "weather")]
    for a, b in pairs:
        print(f"cosine({a},{b})={cosine(word_vector(a), word_vector(b)):.3f}")

    texts = ["dog bites man", "man bites dog"]
    a, b = (embedder.embed(t) for t in texts)
    print(f"order failure: words_used={embedder.words_used(texts[0])}; cosine(dog bites man, man bites dog)={cosine(a,b):.3f}")
    unknown = "SSO onboarding login"
    vec = embedder.embed(unknown)
    print(f"OOV failure: text={unknown!r}; words_used={embedder.words_used(unknown)}; coverage={embedder.coverage(unknown)}; zero_vector={bool(np.linalg.norm(vec)==0)}")
    print(f"polysemy limit: bank vector is one stored vector; cosine(bank, river)={cosine(word_vector('bank'), word_vector('river')):.3f}; cosine(bank, money)={cosine(word_vector('bank'), word_vector('money')):.3f}")

    # A labelled paraphrase from the real Meridian corpus: the question shares no content word with its answer.
    docs = load_docs(ROOT)
    questions = load_questions(ROOT)
    q18 = next(item for item in questions if item["id"] == "q18")
    texts = [" ".join(d["text"].split()) for d in docs]
    question_words = [w for w in tokenize(q18["question"]) if w not in embedder.stop]
    docs_containing = {w: sum(w in tokenize(t) for t in texts) for w in question_words}
    keyword_hits = np.array([sum(w in tokenize(t) for w in question_words) for t in texts])
    vectors = embedder.embed_many(texts)
    scores = vectors @ embedder.embed(q18["question"])
    order = np.argsort(scores)[::-1]
    gold = next(i for i, d in enumerate(docs) if d["doc_id"] == q18["gold_docs"][0])
    top3 = [(docs[int(i)]["doc_id"], round(float(scores[int(i)]), 3)) for i in order[:3]]
    keyword_rank = int(np.argsort(keyword_hits)[::-1].tolist().index(gold)) + 1
    print(f"corpus paraphrase q18: {q18['question']!r}")
    print(f"  question content words and the number of corpus documents containing each: {docs_containing}")
    print(f"  gold {docs[gold]['doc_id']} keyword hits: {int(keyword_hits[gold])} of {len(question_words)}; keyword-count rank among 32 docs: {keyword_rank}")
    print(f"  evidence sentence in the gold doc: {q18['answer_evidence'][:72]}")
    print(f"  GloVe-average top3: {top3}; gold rank: {int(np.where(order == gold)[0][0]) + 1} at {float(scores[gold]):.3f}")
    print("  zero shared vocabulary with the gold document, yet dense vectors rank it first; scores are stand-in-only")

    print("memory arithmetic for 1,000,000 float32 vectors (decimal MB):")
    for dim in (50, 384, 768, 1536):
        mb = 1_000_000 * dim * 4 / 1_000_000
        print(f"  dim={dim:4d}: {mb:,.0f} MB ({mb/1000:.2f} GB)")
    print("Dimension means numbers per text; these sizes are arithmetic, not claims about any model.")


if __name__ == "__main__":
    main()
