"""Review exercise 6: why one cosine threshold cannot separate answerable from unanswerable."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions

emb = GloveAverageEmbedder()
docs = load_docs()
questions = load_questions()
matrix = np.array(emb.embed_many([d["text"] for d in docs]))
best = {}
for q in questions:
    sims = matrix @ emb.embed(q["question"])
    best[q["id"]] = float(sims.max())
ans = [best[q["id"]] for q in questions if q["gold_docs"]]
una = [best[q["id"]] for q in questions if not q["gold_docs"]]
lo_a, hi_a, lo_u, hi_u = round(min(ans), 3), round(max(ans), 3), round(min(una), 3), round(max(una), 3)

# 1. Reproduce the lesson's measured ranges: the two distributions overlap.
assert (lo_a, hi_a) == (0.621, 0.958) and (lo_u, hi_u) == (0.776, 0.922)
assert lo_u < hi_a  # the ranges overlap, so no single cutoff works
print(f"top-1 cosine, 56 answerable: {lo_a}-{hi_a}; 8 unanswerable: {lo_u}-{hi_u}")
# 2. Any threshold in the overlap band either refuses answerable questions or accepts unanswerable ones.
t = 0.9
print(f"at threshold {t}: accepts {sum(v >= t for v in ans)}/56 answerable AND {sum(v >= t for v in una)}/8 unanswerable")
print("cosine is a weak abstention signal on this corpus: calibrate the refusal threshold on labelled examples (lesson eval_generation_metrics)")
