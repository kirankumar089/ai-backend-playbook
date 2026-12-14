"""Small, deterministic retrieval utilities for the Module 11 offline lessons."""
from __future__ import annotations
from collections import Counter
import math
import re

WORD_RE = re.compile(r"[a-z0-9]+")


def terms(text: str) -> list[str]:
    return WORD_RE.findall(text.lower())


def bm25_scores(query: str, docs: list[str], k1: float = 1.2, b: float = 0.75) -> list[float]:
    """Score documents with Okapi BM25; k1 saturates tf and b controls length norm."""
    if not docs:
        return []
    token_docs = [terms(doc) for doc in docs]
    n_docs, avgdl = len(docs), sum(map(len, token_docs)) / len(docs)
    idf = {}
    for q in set(terms(query)):
        df = sum(q in set(doc) for doc in token_docs)
        idf[q] = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
    scores = []
    for doc in token_docs:
        counts = Counter(doc)
        score = 0.0
        for q in set(terms(query)):
            tf = counts[q]
            if tf:
                norm = k1 * (1.0 - b + b * len(doc) / avgdl)
                score += idf[q] * tf * (k1 + 1.0) / (tf + norm)
        scores.append(score)
    return scores


def rank_indices(scores: list[float]) -> list[int]:
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion; rankings contain document indices, rank positions start at 1."""
    if k < 0:
        raise ValueError("k must be non-negative")
    totals = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            totals[doc] = totals.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))


def overlap(query: str, text: str) -> float:
    q = set(terms(query))
    d = set(terms(text))
    return len(q & d) / max(1, len(q))


def rerank(query: str, texts: list[str]) -> list[tuple[int, float]]:
    """Honest rule stand-in: coverage, phrase match, and numeric-token match."""
    q = set(terms(query))
    phrase = " ".join(terms(query))
    out = []
    for i, text in enumerate(texts):
        d = set(terms(text))
        coverage = len(q & d) / max(1, len(q))
        phrase_bonus = 0.5 if phrase and phrase in " ".join(terms(text)) else 0.0
        numeric = set(re.findall(r"\d+(?:\.\d+)?", query)) & set(re.findall(r"\d+(?:\.\d+)?", text))
        out.append((i, coverage + phrase_bonus + 0.25 * bool(numeric)))
    return sorted(out, key=lambda x: (-x[1], x[0]))


def mmr(query: str, candidates: list[str], relevance: list[float], count: int = 3, lam: float = 0.7) -> list[int]:
    """Greedy maximal marginal relevance over Jaccard word overlap as diversity proxy."""
    selected, remaining = [], set(range(len(candidates)))
    while remaining and len(selected) < count:
        def value(i: int) -> float:
            redundancy = max((_jaccard(candidates[i], candidates[j]) for j in selected), default=0.0)
            return lam * relevance[i] - (1.0 - lam) * redundancy
        best = min(remaining, key=lambda i: (-value(i), i))
        selected.append(best)
        remaining.remove(best)
    return selected


def _jaccard(a: str, b: str) -> float:
    left, right = set(terms(a)), set(terms(b))
    return len(left & right) / max(1, len(left | right))
