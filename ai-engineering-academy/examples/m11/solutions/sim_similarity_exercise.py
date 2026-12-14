"""Reference solution: brute-force top-2 against a hand-specified exact result."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np


def top_k(matrix, query, k=2):
    """Score every row against the query with one matrix multiply, return the k best indices."""
    scores = matrix @ query
    return np.argsort(scores)[::-1][:k], scores


def main():
    docs = [
        ("d1", "refund policy", np.array([1.0, 0.0])),
        ("d2", "billing help", np.array([0.8, 0.6])),
        ("d3", "login guide", np.array([0.0, 1.0])),
        ("d4", "pricing sheet", np.array([0.6, -0.8])),
    ]
    query = np.array([0.6, 0.8])
    print("hand check (query [0.6, 0.8]):")
    for doc_id, name, vec in docs:
        print(f"  {doc_id} {name}: {vec.tolist()} dot query = {vec[0]:.1f}*0.6 + {vec[1]:.1f}*0.8 = {float(vec @ query):.2f}")
    matrix = np.array([vec for _, _, vec in docs])
    exact, scores = top_k(matrix, query)
    exact_ids = [docs[int(i)][0] for i in exact]
    print(f"top_k function returns indices {exact.tolist()} -> exact top2 = {exact_ids}")
    print("every row and the query are unit length here, so each dot is also that pair's cosine")
    approx = [2, 0]  # a deliberately incomplete candidate list: it misses the best row d2
    overlap = len(set(exact.tolist()) & set(approx))
    approx_ids = [docs[int(i)][0] for i in approx]
    print(f"approximate top2 = {approx_ids}; overlap with exact = {overlap}; recall@2 = {overlap}/2 = {overlap/2:.1f}")
    print("the approximate list returned plausible rows yet dropped the true best row d2 (0.96)")


if __name__ == "__main__":
    main()
