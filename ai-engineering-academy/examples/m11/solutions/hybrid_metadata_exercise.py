"""Exercise solution: hybrid search and metadata filtering (Module 11, author rag2)."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `m11` imports
from m11.hybrid_lib import bm25_scores, rank_indices, rrf
from offline_rag.embedders import GloveAverageEmbedder

DOCS = [
    ("kb-1", "Refunds are available within 30 calendar days after purchase."),
    ("kb-2", "Refunds after 30 days require a support review."),
    ("kb-3", "Invoices can be downloaded from the billing page."),
    ("kb-4", "A very long document about the company picnic, the refund history committee, and many unrelated words that pad the length considerably without answering anything."),
]

ROWS = [
    {"id": "kb-1", "date": "2025-06-01", "owner": "support", "plan": "basic", "text": DOCS[0][1]},
    {"id": "kb-2", "date": "2024-11-01", "owner": "support", "plan": "basic", "text": DOCS[1][1]},
    {"id": "kb-3", "date": "2025-01-15", "owner": "billing", "plan": "pro", "text": DOCS[2][1]},
    {"id": "kb-4", "date": "2025-05-01", "owner": "tenant-b", "plan": "enterprise", "text": DOCS[3][1]},
]


def main():
    embedder = GloveAverageEmbedder()
    texts = [t for _, t in DOCS]
    query = "refund window"

    dense = [float(v @ embedder.embed(query)) for v in embedder.embed_many(texts)]
    sparse = bm25_scores(query, texts)
    dr, br = rank_indices(dense), rank_indices(sparse)
    print("1) ranks for the query 'refund window' on the 4-document toy corpus (GloVe-average stand-in; not production scores):")
    for i, (doc_id, _) in enumerate(DOCS):
        print(f"  {doc_id}: dense={dr.index(i)+1} bm25={br.index(i)+1} dense_cos={dense[i]:.3f} bm25={sparse[i]:.3f}")

    # 2) fusion: naive weighted sum (scale bug) vs RRF
    naive = [0.5 * dense[i] + 0.5 * sparse[i] for i in range(len(DOCS))]
    fused = [i for i, _ in rrf([dr, br], k=60)]
    print(f"2) naive 50/50 sum order={rank_indices(naive)}; RRF order={fused}")
    print("   BM25's raw scale (up to ~3.4 here) dwarfs cosine (<=1); the rank-based fusion avoids mixing scales.")

    # 3) k sensitivity of RRF: k damps the gap between rank 1 and deeper ranks.
    for k in (0, 10, 60):
        fused = rrf([dr, br], k=k)
        top_gap = fused[0][1] - fused[1][1]
        print(f"3) RRF k={k}: order={[i for i, _ in fused]} top-2 score gap={top_gap:.4f}")

    # 4) metadata filtering: pre-filter, date selection, tenant boundary
    visible = [r for r in ROWS if r["owner"] == "support"]
    latest = max(visible, key=lambda r: r["date"])
    print(f"4) owner=support pre-filter -> {[r['id'] for r in visible]}; newest refund policy={latest['id']} dated {latest['date']}")
    print(f"   a filter that forgets the tenant predicate returns {[r['id'] for r in ROWS if r['plan'] == 'basic' or r['owner'] != 'support']}; kb-4 is another tenant's document: a leak.")
    print("   pre-filter happens before top-k; a post-filter can return fewer than k results.")


if __name__ == "__main__":
    main()
