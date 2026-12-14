"""Review exercise 3: the BM25 hand example, then RRF fusing two rankings that disagree."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from m11.hybrid_lib import bm25_scores, rrf

docs = ["refund refund", "refund invoice invoice", "invoice"]
query = "refund"
scores = bm25_scores(query, docs, k1=1.2, b=0.75)

# 1. The lesson's hand arithmetic: idf=ln(1.6)=0.470; D1 tf=2 -> 0.646; D2 tf=1 -> 0.390; D3 0.
assert [round(s, 3) for s in scores] == [0.646, 0.39, 0.0]
print(f"BM25 k1=1.2 b=0.75 scores={[round(s, 3) for s in scores]} (saturating term frequency, length-normalized)")

# 2. Fuse ranking A (d1 first) with ranking B (d2 first) at k=0: d2 wins on 1/2+1/1.
rank_a, rank_b = [0, 1, 2, 3], [1, 2, 0, 3]
fused = rrf([rank_a, rank_b], k=0)
assert [doc for doc, _ in fused] == [1, 0, 2, 3]
print(f"RRF k=0 fused order: {[doc for doc, _ in fused]} scores={[round(s, 3) for _, s in fused]}")
print("rank fusion needs no score scaling: a rank-1 miss in one list can still win on the other list")
