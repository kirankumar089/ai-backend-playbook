"""Milestone 3 check: dense vs BM25 vs RRF, the metadata filter, and the rule reranker."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from m11.hybrid_lib import bm25_scores, rrf, rerank
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions
emb = GloveAverageEmbedder()
docs = load_docs()
texts = [d["text"] for d in docs]
q20 = next(q for q in load_questions() if q["id"] == "q20")
gold = docs.index(next(d for d in docs if d["doc_id"] == q20["gold_docs"][0]))
# 1. The scale bug: dense gets q20 right, BM25 doesn't, a raw 50/50 average loses both.
dense = [float(v @ emb.embed(q20["question"])) for v in emb.embed_many(texts)]
bm25 = bm25_scores(q20["question"], texts)
naive = [0.5 * dense[i] + 0.5 * bm25[i] for i in range(len(texts))]
dr, br, nr = [sorted(range(len(texts)), key=lambda i: (-s[i], i)) for s in (dense, bm25, naive)]
fused = [idx for idx, _ in rrf([dr, br], k=60)]
assert dr.index(gold) == 0 and br.index(gold) == 11 and nr.index(gold) == 9 and fused.index(gold) == 2
print(f"q20 gold rank: dense {dr.index(gold)+1} (cosine {dense[gold]:.3f}), bm25 {br.index(gold)+1}, raw 50/50 {nr.index(gold)+1}, RRF {fused.index(gold)+1}")
# 2. The stale-policy filter: only MKB-004 survives last_updated >= 2026-01-01.
current = [d["doc_id"] for d in docs if d["last_updated"] >= "2026-01-01" and d["doc_id"] in ("MKB-004", "MKB-005")]
assert current == ["MKB-004"]
print(f"filter last_updated >= 2026-01-01 keeps {current} of the conflict pair; newest policy wins")
# 3. The rule reranker fixes the lesson's 'refund window' fixture: dense had top-1=2, rerank gives 0.
cands = ["Refund requests are handled by the support team after a review.",
         "Refunds are available within 30 calendar days after purchase.",
         "The portal shows refund status."]
after = [i for i, _ in rerank("refund window", cands)]
assert after == [0, 2, 1]
print(f"refund-window fixture: rule-rerank order={after} (precision@1 {int(after[0]==0)}; lesson dense top-1 was 2)")