"""Exercise solution: query rewriting and multi-query retrieval (Module 11, author rag2)."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `m11` imports
from m11.hybrid_lib import rrf
from offline_rag.embedders import GloveAverageEmbedder

SYNONYMS = {
    "refund": "refund reimbursement money back",
    "invoice": "invoice billing bill",
}


def rewrite(query, history=""):
    """A deterministic stand-in for an LLM rewriter (which is not run here)."""
    expanded = query
    for key, extra in SYNONYMS.items():
        if key in query.lower():
            expanded = extra + " " + expanded
    if query.lower().startswith("and for ") and history:
        expanded = history + " " + query[8:]
    return expanded.strip()


def main():
    embedder = GloveAverageEmbedder()
    docs = [
        ("kb-1", "Refunds are available within 30 calendar days after purchase."),
        ("kb-2", "Invoices can be downloaded from the billing page."),
        ("kb-3", "The portal shows refund status."),
        ("kb-4", "Password resets are handled from the account page."),
    ]
    texts = [t for _, t in docs]

    def dense_rank(query):
        qv = embedder.embed(query)
        vecs = embedder.embed_many(texts)
        return sorted(range(len(docs)), key=lambda i: (-float(vecs[i] @ qv), i))

    # 1) follow-up rewriting with history
    bare = "and for enterprise?"
    rewritten = rewrite(bare, history="What is the refund window?")
    print(f"1) follow-up {bare!r} with history -> {rewritten!r}")
    print("   a real LLM rewriter would receive the question and the recent turns (not run here).")

    # 2) multi-query retrieval with RRF (fusion from m11/hybrid-metadata).
    # The first two variants are paraphrases that can miss; the third is a keyword expansion.
    variants = ["refund window", "how long do refunds take", "refund reimbursement money back"]
    rankings = [dense_rank(v) for v in variants]
    fused = rrf(rankings, k=60)
    gold = 0
    print("2) three query variants; gold document is kb-1 (the 30-day refund rule).")
    for variant, ranking in zip(variants, rankings):
        print(f"   {variant!r}: kb-1 rank={ranking.index(gold)+1}")
    single_hits = [int(gold in r[:3]) for r in rankings]
    union_hit = int(gold in set(rankings[0][:3]) | set(rankings[1][:3]) | set(rankings[2][:3]))
    print(f"   per-query recall@3={single_hits}; union recall@3={union_hit}; RRF fused rank of kb-1={[d for d, _ in fused].index(gold)+1}")
    print("   cost arithmetic: 3 variants = 3 retrievals + 3 query embeddings (+ 3 rewrite model calls if an LLM writes them), versus 1 each for a single query.")

    # 3) drift: a rewrite that changes the meaning
    drift = rewrite("refund window for hardware repairs")
    dr = dense_rank(drift)
    print(f"3) drift case: 'refund window for hardware repairs' -> {drift!r}; kb-1 rank={dr.index(gold)+1} (variant-1 rank was {rankings[0].index(gold)+1})")
    print("   no harm on this four-document toy corpus; the same expansion shape measured rank 8 -> 15 on the full corpus in the lesson's demo.")
    print("   the drift check still has to run before the rule ships: a pass here is not a pass on real data.")


if __name__ == "__main__":
    main()
