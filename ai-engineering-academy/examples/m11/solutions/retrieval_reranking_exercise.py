"""Exercise solution: retrieval, reranking and context construction (Module 11, author rag2)."""
from pathlib import Path
import sys
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `m11` and `offline_rag` import
from m11.hybrid_lib import mmr, rerank
from offline_rag.embedders import GloveAverageEmbedder

CANDIDATES = [
    "Refund requests are handled by the support team after a review.",
    "Refunds are available within 30 calendar days after purchase.",
    "The portal shows refund status.",
    "Invoices can be downloaded from the billing page.",
    "Refund forms must be signed by the account owner.",
]


def main():
    embedder = GloveAverageEmbedder()
    tokenizer = Tokenizer.from_file(str(HERE.parent.parent / "m09" / "data" / "gpt2_tokenizer.json"))
    query = "How long does a refund take?"
    qv = embedder.embed(query)
    vectors = embedder.embed_many(CANDIDATES)
    cosine = [float(v @ qv) for v in vectors]
    semantic_order = sorted(range(len(CANDIDATES)), key=lambda i: (-cosine[i], i))

    print("1) cosine ranking with the GloVe-average stand-in (scores are not production scores):")
    for rank, i in enumerate(semantic_order, start=1):
        print(f"  {rank}. cos={cosine[i]:.3f} {CANDIDATES[i]}")

    # 2) the rule reranker (a transparent stand-in, not a cross-encoder model)
    rule_order = [i for i, _ in rerank(query, CANDIDATES)]
    print(f"2) rule-rerank order: {rule_order}; top-1 changed: {semantic_order[0] != rule_order[0]}")
    print("   the rule reads query+chunk together as term sets; a real cross-encoder reads them as one text.")

    # 3) MMR with the relevance scores above, lambda 0.7 and 0.3
    for lam in (0.7, 0.3):
        picks = mmr(query, CANDIDATES, cosine, count=3, lam=lam)
        print(f"3) MMR lambda={lam}: picks={picks} -> {[CANDIDATES[i][:34] for i in picks]}")

    # 4) context budget with the GPT-2 tokenizer (local file)
    budget, reserve = 120, 30
    used, kept = 0, []
    for rank, i in enumerate(semantic_order, start=1):
        line = f"[doc#chunk{rank}] {CANDIDATES[i]}"
        cost = len(tokenizer.encode(line).ids)
        if used + cost > budget - reserve:
            break
        kept.append(line)
        used += cost
    print(f"4) budget={budget} reserve={reserve}: fit {len(kept)} chunks, {used} tokens used")
    for line in kept:
        print(f"   {line}")
    whole = len(tokenizer.encode("Answer only from the evidence above.\n" + "\n".join(kept)).ids)
    print(f"   the whole prompt with the instruction line costs {whole} tokens")
    tight_budget = 85
    used, kept_tight = 0, []
    for rank, i in enumerate(semantic_order, start=1):
        line = f"[doc#chunk{rank}] {CANDIDATES[i]}"
        cost = len(tokenizer.encode(line).ids)
        if used + cost > tight_budget - reserve:
            break
        kept_tight.append(line)
        used += cost
    print(f"   with a tighter budget of {tight_budget} only {len(kept_tight)} chunks fit; the relevant chunk at semantic rank 3 would be cut - the debugging story.")


if __name__ == "__main__":
    main()
