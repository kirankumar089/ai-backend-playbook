"""Bag of words, hand-checkable TF-IDF, n-grams, and a keyword-search failure."""
import csv
import math
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

DATA = Path(__file__).resolve().parents[2] / "datasets" / "tickets_synthetic.csv"


def tickets():
    with DATA.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    first = "dog bites man"
    second = "man bites dog"
    print("unigram counts, dog bites man:", dict(sorted(Counter(first.split()).items())))
    print("unigram counts, man bites dog:", dict(sorted(Counter(second.split()).items())))
    print("bag-of-words vectors equal:", Counter(first.split()) == Counter(second.split()))
    print("unigram counts not working / working not:", dict(Counter("not working".split())), dict(Counter("working not".split())))
    bigram_analyzer = CountVectorizer(ngram_range=(2, 2)).build_analyzer()
    print("bigrams for not working / working not:", bigram_analyzer("not working"), bigram_analyzer("working not"))

    docs = ["the login refund", "the login", "the refund refund"]
    terms = ["the", "login", "refund"]
    counts = np.array([[1, 1, 1], [1, 1, 0], [1, 0, 2]], dtype=float)
    df = np.array([3, 2, 2])
    plain_idf = np.log(len(docs) / df)
    smooth_idf = np.log((1 + len(docs)) / (1 + df)) + 1
    weighted_hand = counts * smooth_idf
    norms = np.linalg.norm(weighted_hand, axis=1, keepdims=True)
    normalized_hand = weighted_hand / norms
    print("three-document vocabulary:", terms)
    print("count matrix by hand:", counts.astype(int).tolist())
    print("document frequency (docs containing each term):", df.tolist())
    print("plain idf ln(N/df):", plain_idf.round(6).tolist())
    print("smoothed idf 1 + ln((1+N)/(1+df)):", smooth_idf.round(6).tolist())
    print("raw count TF times smoothed IDF:", weighted_hand.round(6).tolist())
    print("L2 row lengths before normalization:", norms.ravel().round(6).tolist())
    print("hand-normalized TF-IDF:", normalized_hand.round(6).tolist())

    vectorizer = TfidfVectorizer(norm=None)
    sklearn_unnormalized = vectorizer.fit_transform(docs).toarray()
    order = [int(vectorizer.vocabulary_[term]) for term in terms]
    sklearn_unnormalized = sklearn_unnormalized[:, order]
    print("scikit-learn version:", __import__("sklearn").__version__)
    print("sklearn norm=None IDF in chosen term order:", vectorizer.idf_[order].round(6).tolist())
    print("sklearn norm=None TF-IDF:", sklearn_unnormalized.round(6).tolist())
    default = TfidfVectorizer()
    sklearn_default = default.fit_transform(docs).toarray()
    default_order = [int(default.vocabulary_[term]) for term in terms]
    sklearn_default = sklearn_default[:, default_order]
    print("sklearn default (smoothed, L2 normalized) matches hand:", bool(np.allclose(sklearn_default, normalized_hand)))
    print("sklearn default TF-IDF:", sklearn_default.round(6).tolist())
    print("cosine scores, default unit rows:", (sklearn_default @ sklearn_default.T).round(6).tolist())

    rows = tickets()
    corpus = [row["text"] for row in rows]
    sizes = []
    for maximum in (1, 2, 3):
        vectorizer = CountVectorizer(ngram_range=(1, maximum))
        matrix = vectorizer.fit_transform(corpus)
        sizes.append((maximum, len(vectorizer.vocabulary_), matrix.shape[0], matrix.nnz))
    print("synthetic tickets: (max n, vocabulary features, tickets, nonzero counts):", sizes)

    paraphrase_docs = ["refund issued"]
    keyword = CountVectorizer()
    keyword.fit(paraphrase_docs)
    query_vector = keyword.transform(["get my money back"])
    print("keyword paraphrase probe - document:", paraphrase_docs[0])
    print("query:", "get my money back")
    print("shared known query terms:", int(query_vector.nnz), "document found:", bool(query_vector.nnz))
    print("this tiny invented probe demonstrates exact word overlap only; it is not a retrieval benchmark")


if __name__ == "__main__":
    main()
