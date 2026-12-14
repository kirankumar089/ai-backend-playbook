"""Reference: compare counts and TF-IDF conventions by hand."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


def main():
    docs = ["the login refund", "the login", "the refund refund"]
    terms = ["the", "login", "refund"]
    counts = np.array([[1, 1, 1], [1, 1, 0], [1, 0, 2]], dtype=float)
    df = np.array([3, 2, 2])
    idf = np.log((1 + len(docs)) / (1 + df)) + 1
    weights = counts * idf
    hand = weights / np.linalg.norm(weights, axis=1, keepdims=True)
    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform(docs).toarray()
    order = [vectorizer.vocabulary_[term] for term in terms]
    sklearn_values = matrix[:, order]
    print("hand-normalized rows:", hand.round(6).tolist())
    print("sklearn default rows:", sklearn_values.round(6).tolist())
    print("match:", bool(np.allclose(hand, sklearn_values)))


if __name__ == "__main__":
    main()
