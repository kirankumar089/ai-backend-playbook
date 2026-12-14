"""Offline query rewriting, multi-query RRF, decomposition and HyDE on the Meridian corpus."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from m11.hybrid_lib import rrf
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions

ROOT = HERE.parents[1]

# Scripted rewrites keep this offline: a production rewriter is an LLM call and is not run here.
FOLLOWUP_REWRITES = {
    ("Which plans include SAML single sign-on?", "what about Basic?"): "Does Basic include SAML single sign-on?",
}
MULTI_QUERY_VARIANTS = {
    "Can we use our own login gateway for teammates?": [
        "bring your own identity provider single sign-on",
        "SAML single sign-on supported plans",
    ],
}
BLIND_EXPANSIONS = {
    "How long after issue is an invoice due?": "How long after issue is an invoice due, calendar days?",
}
DECOMPOSITIONS = {
    "What is the invoice due date, and what happens after a recurring payment is declined?": [
        "What is the invoice due date?",
        "What happens after a recurring payment is declined?",
    ],
}


def main():
    docs = load_docs()
    questions = load_questions()
    texts = [d["text"] for d in docs]
    doc_index = {d["doc_id"]: i for i, d in enumerate(docs)}
    emb = GloveAverageEmbedder()
    vectors = emb.embed_many(texts)

    def ranks(query):
        v = emb.embed(query)
        return sorted(range(len(texts)), key=lambda i: (-float(vectors[i] @ v), i))

    def show(label, qid, query, rewritten):
        item = next(q for q in questions if q["id"] == qid)
        gold = doc_index[item["gold_docs"][0]]
        before, after = ranks(query), ranks(rewritten)
        print(f"{label}: {query!r} -> {rewritten!r}; gold={item['gold_docs'][0]}; original_rank={before.index(gold) + 1}; rewrite_rank={after.index(gold) + 1}")

    print("all rewrites are deterministic scripted rules so the run stays offline; a real rewriter is an LLM call over question + recent conversation, not run here.")
    # Conversation follow-up: history is q06, user then asks 'what about Basic?'. The useful doc
    # is MKB-004 (current plan limits); bare follow-up words cannot find it.
    raw = ranks("what about Basic?")
    rewritten = ranks(FOLLOWUP_REWRITES[("Which plans include SAML single sign-on?", "what about Basic?")])
    print(f"conversation follow-up: 'Which plans include SAML single sign-on?' then 'what about Basic?' -> {FOLLOWUP_REWRITES[('Which plans include SAML single sign-on?', 'what about Basic?')]!r}")
    print(f"  ranks of the Basic plan doc MKB-004: follow-up alone={raw.index(doc_index['MKB-004']) + 1}; rewritten={rewritten.index(doc_index['MKB-004']) + 1}")
    show("blind expansion drift", "q33", "How long after issue is an invoice due?", BLIND_EXPANSIONS["How long after issue is an invoice due?"])
    print("rewrite changes query wording, not source facts; the drift case shows an expansion that moved the query toward the wrong neighbourhood, so every rewrite rule must be measured.")

    # Multi-query: several paraphrase variants, union of hits, then RRF fusion from m11/hybrid-metadata.
    q22 = next(q for q in questions if q["id"] == "q22")
    query = q22["question"]
    gold = doc_index[q22["gold_docs"][0]]
    rs = [ranks(query)] + [ranks(v) for v in MULTI_QUERY_VARIANTS[query]]
    for name, r in zip(("single", "variant1", "variant2"), rs):
        print(f"multi-query {name}={query if name == 'single' else MULTI_QUERY_VARIANTS[query][0 if name == 'variant1' else 1]!r}: gold rank={r.index(gold) + 1}")
    union = set(rs[0][:3]) | set(rs[1][:3]) | set(rs[2][:3])
    fused = rrf(rs, k=60)
    print(f"multi-query: single recall@3={int(gold in rs[0][:3])}; union recall@3={int(gold in union)}; RRF fused rank={next(i for i, (d, _) in enumerate(fused, 1) if d == gold)}")
    print("cost arithmetic: N queries means N retrievals + N query embeddings (and N rewrite calls if an LLM writes them); 3 queries => 3 retrievals + 3 query embeddings + 3 rewrite-model calls, versus 1 each.")

    # Decomposition on a real multi-document question (q52 needs MKB-002 and MKB-003).
    q52 = next(q for q in questions if q["id"] == "q52")
    parts = DECOMPOSITIONS[q52["question"]]
    whole = ranks(q52["question"])
    print(f"decomposition (real q52, gold {q52['gold_docs']}): combined question ranks gold docs {[whole.index(doc_index[g]) + 1 for g in q52['gold_docs']]}")
    for part in parts:
        pr = ranks(part)
        print(f"  part {part!r} ranks {[pr.index(doc_index[g]) + 1 for g in q52['gold_docs']]}")
    print("retrieve each part independently, then merge contexts and demand citations from both documents.")

    # Hypothetical document embeddings (HyDE): query embedding vs canned hypothetical, tiny fixture.
    hypo = "Customers can get refunds within 30 days by contacting support."
    real = "Refund requests must be opened within 30 calendar days of the original charge."
    wrong = "Customers get refunds within 365 days automatically."
    query2 = "refund period"
    docs3 = [("real", real), ("invoice", "Invoices list the billing period, subtotal, tax amount, total, and status."), ("other", "Password reset uses the account page.")]
    hvec = emb.embed(hypo)
    fixture_vecs = emb.embed_many([t for _, t in docs3])
    hypo_rank = sorted(range(len(docs3)), key=lambda i: (-float(fixture_vecs[i] @ hvec), i))
    wrong_rank = sorted(range(len(docs3)), key=lambda i: (-float(fixture_vecs[i] @ emb.embed(wrong)), i))
    qv3 = emb.embed(query2)
    direct = sorted(range(len(docs3)), key=lambda i: (-float(fixture_vecs[i] @ qv3), i))
    print(f"HyDE scripted hypothetical={hypo!r}; direct-query top={docs3[direct[0]][0]}; hypothetical top={docs3[hypo_rank[0]][0]}; target=real")
    print(f"HyDE risk: false hypothetical={wrong!r}; its nearest real doc={docs3[wrong_rank[0]][0]}; the stand-in embedder cannot punish the false detail (bag-of-words average), a real sentence encoder might filter it differently.")
    print("These are GloVe-average stand-in similarities over a tiny fixture, not evidence that HyDE works in production.")
    print("Gao et al. describe a generated hypothetical document that captures relevance patterns but is unreal and may contain false details; an encoder embeds it to find a neighbourhood of real documents.")

if __name__ == "__main__":
    main()
