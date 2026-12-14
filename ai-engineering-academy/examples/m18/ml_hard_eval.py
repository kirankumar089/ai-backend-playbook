import random
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_llm.toylm import make_model
from sklearn.metrics import accuracy_score
from sklearn.utils import resample
# A deterministic tiny language model still changes sampled completion across seeds.
model=make_model(); texts=[]
for seed in range(8):
    texts.append(model.generate(random.Random(seed), prompt="question", max_tokens=8))
print("toy generations", len(set(texts)), "distinct of", len(texts))
print("samples", " | ".join(texts[:4]))
# Intentionally wording-sensitive rule stand-in; the effect is built into this rule.
def reply(prompt):
    return "approved" if "please" in prompt.lower() else "denied"
print("wording stand-in", reply("please approve refund"), "/", reply("approve refund"))
# Goodhart toy: optimize exact string overlap, allowing a useless repeated-token answer to win.
reference="refund approved today"; candidates=["refund approved today", "refund refund refund refund"]
def exact_score(s): return int(s == reference)
def overlap(s): return sum(w in reference.split() for w in s.split())
best=max(candidates,key=overlap)
print("candidate exact scores", [exact_score(c) for c in candidates])
print("overlap chooses", best, "exact", exact_score(best), "tokens", len(best.split()))
# 64 binary question outcomes, seeded bootstrap interval for accuracy.
truth=np.array([1]*46+[0]*18); pred=np.array([1]*42+[0]*4+[1]*6+[0]*12)
acc=accuracy_score(truth,pred); rng=np.random.default_rng(2); boots=[]
for _ in range(1000):
    idx=rng.integers(0,64,64); boots.append(accuracy_score(truth[idx],pred[idx]))
lo,hi=np.percentile(boots,[2.5,97.5]); print("toy labelled accuracy",round(acc,3),"bootstrap 95 CI",[round(float(lo),3),round(float(hi),3)],"n=64 seed=2")
print("synthetic demonstration only; bootstrap resamples questions, not new users")
