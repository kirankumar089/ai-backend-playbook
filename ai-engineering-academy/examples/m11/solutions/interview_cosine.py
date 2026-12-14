"""Review exercise 2: cosine top-2 by hand, then recall@2 against a deliberately incomplete list."""
import numpy as np

Q = np.array([1.0, 0.0])
docs = {"refund policy": np.array([0.8, 0.6]), "password reset": np.array([0.0, 1.0]),
        "invoice status": np.array([0.6, 0.8]), "payment terms": np.array([1.0, 0.0])}
scores = {name: float(Q @ v / (np.linalg.norm(Q) * np.linalg.norm(v))) for name, v in docs.items()}
exact = sorted(scores, key=lambda n: (-scores[n], n))[:2]

# 1. Hand check: 'payment terms' is perfectly aligned (1.0); 'refund policy' gives 0.8.
assert exact == ["payment terms", "refund policy"]
assert abs(scores["refund policy"] - 0.8) < 1e-12 and scores["payment terms"] == 1.0
print("cosines:", {n: round(s, 3) for n, s in scores.items()})

# 2. An approximate candidate list that drops the true best row: recall@2 counts the overlap.
approximate = ["refund policy", "invoice status", "password reset"]
shared = set(exact) & set(approximate)
recall = len(shared) / 2
assert recall == 0.5
print(f"exact top-2 {exact}; approximate list keeps only {sorted(shared)}; recall@2 = {len(shared)}/2 = {recall}")
print("recall here = shared IDs / k, not 'fraction of all relevant passages'; an approximate index is judged against the exact answer")
