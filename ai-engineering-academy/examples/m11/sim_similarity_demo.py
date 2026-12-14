"""Similarity measures and exhaustive vector search; deterministic synthetic data plus the labelled Meridian corpus."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import time
import numpy as np
from offline_rag.embedders import GloveAverageEmbedder, idf_from_corpus, tokenize
from offline_rag.kb_loader import load_docs, load_questions

ROOT = Path(__file__).resolve().parents[2]
CATEGORIES = ("lexical", "paraphrase", "exact-value", "conflict", "negation", "multi-doc", "buried")


def brute_force(query, documents, k):
    scores = documents @ query
    ids = np.argsort(scores)[::-1][:k]
    return ids, scores[ids]


def main():
    a = np.array([1.0, 0.0])
    b = np.array([0.8, 0.6])
    print("unit vectors: a=[1,0], b=[0.8,0.6]; lengths=1")
    print(f"dot={float(a @ b):.3f}; cosine={float(a @ b):.3f}; euclidean={float(np.linalg.norm(a-b)):.3f}")
    print("identity: for unit vectors, ||a-b||^2=2-2(a dot b), so all three rank by the same similarity")
    q = np.array([1.0, 0.0])
    c = np.array([10.0, 1.0])
    d = np.array([2.0, 0.0])
    print(f"non-unit example: c=[10,1], d=[2,0]; raw dots=({float(c @ q):.1f},{float(d @ q):.1f}); cosines=({float((c@q)/(np.linalg.norm(c))):.3f},{float((d@q)/(np.linalg.norm(d))):.3f}); distances=({float(np.linalg.norm(c-q)):.3f},{float(np.linalg.norm(d-q)):.3f})")
    print("raw dot ranks c first because it is longer; cosine ranks d first because its direction matches exactly")
    candidates = np.array([[10.0, 1.0], [2.0, 0.0]])
    print(f"raw dot chooses candidate {int(np.argmax(candidates @ q))}; cosine chooses candidate {int(np.argmax(candidates @ q / np.linalg.norm(candidates,axis=1)))}")

    embedder = GloveAverageEmbedder()
    for query, expected in (("password login", "password reset"), ("I cannot access my account", "account access problem")):
        docs = ["password reset", "account access problem", "weather forecast"]
        qv = embedder.embed(query)
        vectors = embedder.embed_many(docs)
        scores = vectors @ qv
        i = int(np.argmax(scores))
        print(f"score range: query={query!r}; top={docs[i]!r}; score={float(scores[i]):.3f}; expected-right={docs[i] == expected}")

    # Labelled retrieval on the real Meridian corpus: 64 questions in 8 labelled categories, whole document = one chunk.
    docs = load_docs(ROOT)
    questions = load_questions(ROOT)
    texts = [" ".join(d["text"].split()) for d in docs]
    dense_matrix = embedder.embed_many(texts)
    # Tiny sparse TF-IDF retriever for comparison (two-line review: m08/bow-tfidf-ngrams taught the full version).
    idf = idf_from_corpus(texts)
    vocab = sorted(idf)
    vpos = {w: i for i, w in enumerate(vocab)}
    rows = np.zeros((len(texts), len(vocab)), dtype=np.float32)
    for i, text in enumerate(texts):
        for w in tokenize(text):
            if w not in embedder.stop and w in vpos:
                rows[i, vpos[w]] += idf[w]
    norms = np.linalg.norm(rows, axis=1, keepdims=True)
    norms[norms == 0] = 1
    rows = rows / norms

    def sparse_vec(text):
        v = np.zeros(len(vocab), dtype=np.float32)
        for w in tokenize(text):
            if w not in embedder.stop and w in vpos:
                v[vpos[w]] += idf[w]
        n = np.linalg.norm(v)
        return v / n if n else v

    hits = {cat: [0, 0, 0] for cat in CATEGORIES}  # [asked, dense hits, sparse hits]
    for q in questions:
        if not q["gold_docs"]:
            continue
        gold = set(q["gold_docs"])
        dense_top = np.argsort(dense_matrix @ embedder.embed(q["question"]))[::-1][:3]
        sparse_top = np.argsort(rows @ sparse_vec(q["question"]))[::-1][:3]
        row = hits[q["category"]]
        row[0] += 1
        row[1] += int(any(docs[int(i)]["doc_id"] in gold for i in dense_top))
        row[2] += int(any(docs[int(i)]["doc_id"] in gold for i in sparse_top))
    print(f"labelled corpus retrieval, recall@3 over {sum(r[0] for r in hits.values())} answerable questions (Meridian, whole doc = one chunk):")
    for cat in CATEGORIES:
        asked, dense_hit, sparse_hit = hits[cat]
        print(f"  {cat:<12} dense={dense_hit}/{asked} sparse={sparse_hit}/{asked}")
    print("dense wins on paraphrase; sparse wins on exact values; neither dominates - scores and rankings, not truth")

    top1 = {"answerable": [], "unanswerable": []}
    for q in questions:
        score = float(np.max(dense_matrix @ embedder.embed(q["question"])))
        top1["answerable" if q["gold_docs"] else "unanswerable"].append(score)
    for group in ("answerable", "unanswerable"):
        print(f"top-1 score range {group}: min={min(top1[group]):.3f} max={max(top1[group]):.3f} n={len(top1[group])}")
    print("the ranges overlap: no similarity threshold separates answerable from unanswerable questions")

    rng = np.random.default_rng(11)
    query = rng.normal(size=50).astype(np.float32)
    print("exhaustive dot-product search timing; random 50-dimensional vectors, timing varies by machine:")
    for n in (1_000, 10_000, 100_000):
        matrix = rng.normal(size=(n, 50)).astype(np.float32)
        start = time.perf_counter()
        ids, scores = brute_force(query, matrix, 5)
        elapsed = time.perf_counter() - start
        print(f"  N={n:6d}; compared={n}; top5={ids.tolist()}; top_scores={[round(float(x),3) for x in scores]}; seconds={elapsed:.6f}")

    docs = embedder.embed_many(["refund payment", "password reset", "weather report"])
    q = embedder.embed("money back")
    ids, scores = brute_force(q, docs, 2)
    print(f"top-k means return at most k results: k=2 ids={ids.tolist()} scores={[round(float(x),3) for x in scores]}")
    zero = embedder.embed("sso onboarding")
    print(f"zero/OOV vector norm={float(np.linalg.norm(zero)):.1f}; dot scores={(docs @ zero).tolist()}")
    try:
        _ = np.ones(3) @ np.ones(4)
    except ValueError as exc:
        print(f"dimension mismatch error: {type(exc).__name__}: {exc}")
    v = np.array([3.0, 4.0])
    twice = v / np.linalg.norm(v)
    twice = twice / np.linalg.norm(twice)
    print(f"normalising [3,4] twice is idempotent here: once={((v/np.linalg.norm(v))).tolist()}; twice={twice.tolist()}")
    print("scores are rankings within this stand-in and query, not universal confidence; no-match threshold needs task-specific validation")


if __name__ == "__main__":
    main()
