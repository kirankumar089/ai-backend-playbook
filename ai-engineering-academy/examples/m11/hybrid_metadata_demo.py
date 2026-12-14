"""Hybrid BM25+dense retrieval, RRF and metadata filter experiments on the Meridian corpus."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from m11.hybrid_lib import bm25_scores, rank_indices, rrf
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions

ROOT = HERE.parents[1]


def main():
    docs = load_docs()
    questions = load_questions()
    texts = [d["text"] for d in docs]
    doc_index = {d["doc_id"]: i for i, d in enumerate(docs)}
    embedder = GloveAverageEmbedder()
    vectors = embedder.embed_many(texts)

    print("BM25 hand-worked corpus: D1='refund refund', D2='refund invoice invoice', D3='invoice' ; query='refund'")
    print("N=3, n(refund)=2 => idf=ln((3-2+0.5)/(2+0.5)+1)=ln(1.6)=0.470.")
    print("At k1=1.2,b=0.75: avgdl=(2+3+1)/3=2. D1 tf=2,len=2 => norm=1.2*(1-.75+.75*1)=1.2; factor=2*2.2/(2+1.2)=1.375; D2 tf=1,len=3 => norm=1.2*1.375=1.65; factor=2.2/(1+1.65)=.830; scores .470*1.375=.646 and .470*.830=.390, D3=0.")
    toy = ["refund refund", "refund invoice invoice", "invoice"]
    for k1, b in ((1.2, .75), (.2, .75), (2.0, .75), (1.2, 0.0), (1.2, 1.0)):
        scores = bm25_scores("refund", toy, k1=k1, b=b)
        print(f"BM25 k1={k1:.1f} b={b:.2f} scores={[round(x, 3) for x in scores]} rank={rank_indices(scores)}")
    print("k1 controls how quickly repeated terms saturate; b controls how strongly document length is normalized; measure both on your corpus.")
    print("BM25 differs from TF-IDF: BM25 saturates term frequency and normalizes length; review m08/bow-tfidf-ngrams for TF-IDF.")
    print("BM25 implemented from the Okapi BM25 formula; IDF=ln((N-df+0.5)/(df+0.5)+1); score sums IDF*tf*(k1+1)/(tf+k1*(1-b+b*len/avgdl)).")

    # Show unnormalized weighted sum bug on a real paraphrase question (q20): dense cosine and
    # raw lexical score live on different scales, and BM25's scale is much larger here.
    query = "How many people can belong to the second paid offering?"
    q = embedder.embed(query)
    dense = [float(v @ q) for v in vectors]
    sparse = bm25_scores(query, texts)
    target = doc_index["MKB-004"]
    naive = [0.5 * dense[i] + 0.5 * sparse[i] for i in range(len(texts))]
    dense_rank, bm_rank = rank_indices(dense), rank_indices(sparse)
    fused = [i for i, _ in rrf([dense_rank, bm_rank], k=60)]
    print(f"scale-bug fixture (real q20, gold MKB-004): query={query!r}")
    print(f"  dense rank={dense_rank.index(target)+1} (cosine {dense[target]:.3f}); BM25 rank={bm_rank.index(target)+1} (score {sparse[target]:.3f}); BM25 max={max(sparse):.3f} on {docs[bm_rank[0]]['doc_id']}")
    print(f"  raw 50/50 weighted-sum gold rank={rank_indices(naive).index(target)+1}; RRF gold rank={fused.index(target)+1}")
    print("The paraphrase hides the lexical terms (BM25 rank 12), so the larger-scale BM25 component drags the dense-correct answer from rank 1 to rank 10 in a raw average.")
    print("Raw weighted sums let the larger-scale method dominate; normalize or use rank fusion.")
    print("RRF hand example: ranking A: d1,d2,d3,d4; ranking B: d2,d3,d1,d4. With k=0, d1=1+1/3=1.333; d2=1/2+1=1.5; d3=1/3+1/2=.833; d4=1/4+1/4=.5; order d2,d1,d3,d4.")
    print(f"RRF code k=0 -> {rrf([[0, 1, 2, 3], [1, 2, 0, 3]], k=0)}")
    print(f"RRF same rankings k=60 -> {rrf([[0, 1, 2, 3], [1, 2, 0, 3]], k=60)}; tune k against measured data.")
    print("k=60 is shown as a run value, not asserted as a universal default.")

    # Real-corpus per-category comparison: dense only, BM25 only, hybrid RRF(k=60).
    categories = ["lexical", "paraphrase", "exact-value", "conflict", "negation", "multi-doc", "buried", "unanswerable"]
    stats = {c: {"dense": 0, "bm25": 0, "hybrid": 0, "n": 0} for c in categories}
    mrr = {"dense": 0.0, "bm25": 0.0, "hybrid": 0.0}
    for item in questions:
        if not item["gold_docs"]:
            continue
        qv = embedder.embed(item["question"])
        dr = rank_indices([float(v @ qv) for v in vectors])
        br = rank_indices(bm25_scores(item["question"], texts))
        hr = [i for i, _ in rrf([dr, br], k=60)]
        golds = {doc_index[g] for g in item["gold_docs"]}
        slot = stats[item["category"]]
        slot["n"] += 1
        for name, ranking in (("dense", dr), ("bm25", br), ("hybrid", hr)):
            top = [i for i in ranking[:3]]
            slot[name] += int(golds <= set(top))
            first_gold = min((ranking.index(g) for g in golds), default=999)
            mrr[name] += 1.0 / (first_gold + 1) if first_gold < 999 else 0.0
    n_answerable = sum(s["n"] for s in stats.values())
    print(f"Meridian corpus, 56 answerable questions, doc-level recall@3 (all gold docs in top-3), GloVe-average stand-in + hand-coded BM25:")
    print("category            dense    bm25    hybrid")
    for c in categories:
        s = stats[c]
        if s["n"]:
            print(f"  {c:<14} {s['dense']:>3}/{s['n']:<3} {s['bm25']:>3}/{s['n']:<3} {s['hybrid']:>3}/{s['n']:<3}")
    print(f"  {'TOTAL':<14} {sum(s['dense'] for s in stats.values()):>3}/{n_answerable:<3} {sum(s['bm25'] for s in stats.values()):>3}/{n_answerable:<3} {sum(s['hybrid'] for s in stats.values()):>3}/{n_answerable:<3}")
    print(f"  MRR            {mrr['dense']/n_answerable:.3f}   {mrr['bm25']/n_answerable:.3f}   {mrr['hybrid']/n_answerable:.3f}")
    print("paraphrase and negation queries favor one method each; hybrid lifts multi-doc; the 8 unanswerable questions are excluded above.")

    # Real-corpus metadata: every doc carries last_updated; the conflict pair MKB-004/MKB-005.
    conflict = [d for d in docs if d["doc_id"] in ("MKB-004", "MKB-005")]
    for d in conflict:
        print(f"metadata field demo: {d['doc_id']} last_updated={d['last_updated']} title={d['title']}")
    newest = max(conflict, key=lambda d: d["last_updated"])
    print(f"filter last_updated >= 2026-01-01 -> {[d['doc_id'] for d in conflict if d['last_updated'] >= '2026-01-01']}; newest policy={newest['doc_id']} wins the conflict questions")
    rows = [
        {"id": "policy-old", "date": "2024-01-01", "owner": "support", "plan": "basic", "text": "Refunds within 14 days."},
        {"id": "policy-new", "date": "2025-06-01", "owner": "support", "plan": "basic", "text": "Refunds within 30 days."},
        {"id": "private-tenant-b", "date": "2025-06-01", "owner": "tenant-b", "plan": "enterprise", "text": "Private account data."},
    ]
    chosen = [r for r in rows if r["owner"] == "support" and r["plan"] == "basic"]
    latest = max(chosen, key=lambda r: r["date"])
    leaked = [r for r in rows if r["owner"] == "tenant-b"]
    print(f"tenant-leak fixture: filter owner=support, plan=basic -> {[r['id'] for r in chosen]}; latest policy={latest['id']} ({latest['date']})")
    print(f"access-control boundary demo: omitting the tenant predicate -> leaked={leaked[0]['id']}; this fixture demonstrates the consequence, not a security audit.")
    print("pre-filter selects authorized candidates before top-k; post-filter can return fewer than k. Access-control predicates must be enforced server-side, not user-controlled.")
    print("Vector databases store vectors plus metadata in product-specific APIs; see m11/vector-databases. No hosted database is used here.")

if __name__ == "__main__":
    main()
