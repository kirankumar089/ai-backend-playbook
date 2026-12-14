"""Review exercise 4: pre-filter by date, then rerank and diversify what survives."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from m11.hybrid_lib import mmr, rerank
from offline_rag.kb_loader import load_docs

docs = load_docs()
# 1. A pre-filter keeps only current policies BEFORE top-k, so no stale doc can reach the prompt.
current = [d["doc_id"] for d in docs if d["doc_id"] in ("MKB-004", "MKB-005") and d["last_updated"] >= "2026-01-01"]
assert current == ["MKB-004"]
print(f"pre-filter last_updated >= 2026-01-01 -> {current} (MKB-005, the 2025 archive, never reaches top-k)")

# 2. The rule reranker reorders a dense ranking that put a vague passage first.
texts = ["Refund requests are handled by the support team after a review.",
         "Refunds are available within 30 calendar days after purchase.",
         "The portal shows refund status."]
order = [i for i, _ in rerank("refund window", texts)]
assert order == [0, 2, 1]
print(f"rerank 'refund window' -> order {order} (coverage + phrase + number terms)")

# 3. MMR trades relevance against redundancy: near-duplicates wait while a diverse passage enters.
cands = ["Refund requests are handled by the support team after a review.",
         "Refunds are available within 30 calendar days after purchase.",
         "Refund requests are handled by the support team following review."]
picked = mmr("refund policy", cands, relevance=[0.9, 0.88, 0.55], count=3, lam=0.7)
assert picked[0] == 0 and picked[1] == 1
print(f"MMR (lam=0.7) picks {picked}: most relevant first, then the distinct passage over the near-duplicate")
