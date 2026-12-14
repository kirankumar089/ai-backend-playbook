"""Offline toy metrics and a golden-set regression suite."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m11"))
from sklearn.metrics import accuracy_score, cohen_kappa_score
from offline_llm.toylm import ToyLM, tokenize
from eval_regression_harness import diff
import numpy as np

def answer(version, category):
    return "unsupported response" if version == "v2" and category == "security" else "verified response"
def ci(values):
    rng = np.random.default_rng(0); a = np.asarray(values, dtype=float)
    means = [rng.choice(a, size=len(a), replace=True).mean() for _ in range(1000)]
    return np.percentile(means, [2.5, 97.5])
def main():
    ref, pred = "refund arrives in five days", "refund arrives after five days"
    a, b = set(tokenize(ref)), set(tokenize(pred)); overlap = len(a & b)
    print(f"exact_match={int(ref == pred)} overlap_f1={2*overlap/(len(a)+len(b)):.3f} rouge1_recall={overlap/len(a):.3f}")
    gold, choice = [1, 2, 0, 3], [1, 0, 0, 3]
    print(f"multiple_choice={accuracy_score(gold, choice):.2f} ({sum(x==y for x,y in zip(gold,choice))}/{len(gold)})")
    lm = ToyLM(["red blue green now", "red blue green later"]); toks = tokenize("red blue green now")
    ps = [lm.next_probs(a)[b] for a,b in zip(["<start>"]+toks[:-1], toks)]; ppl = (1.0 / __import__("math").prod(ps)) ** (1/len(toks))
    print(f"bigram_probs={','.join(f'{p:.2f}' for p in ps)} perplexity={ppl:.3f}")
    print(f"hand: (1*1*1*1/2)^(-1/4)=2^(1/4)={2**.25:.3f}")
    r1 = [1]*15+[0]*5; r2 = [1]*13+[0]*7; agree = sum(x==y for x,y in zip(r1,r2)); po=agree/20; pe=(15*13+5*7)/400
    print(f"raters_agree={agree}/20={po:.2f} kappa=({po:.3f}-{pe:.3f})/(1-{pe:.3f})={cohen_kappa_score(r1,r2):.3f}")
    rows=[]
    for cat in ("billing","account","shipping","security"):
        for i in range(5):
            ok="verified" in answer("v2",cat); rows.append({"id":f"{cat}-{i+1}","category":cat,"correct":ok,"hit":ok})
    v1={"records":[dict(r,correct="verified" in answer("v1",r["category"]),hit=True) for r in rows]}; v2={"records":rows}
    regressions, improvements=diff(v1,v2); v1_ci=ci([r["correct"] for r in v1["records"]]); v2_ci=ci([r["correct"] for r in rows if r["category"]=="security"])
    print("golden v1: billing=5/5 account=5/5 shipping=5/5 security=5/5")
    print("golden v2: billing=5/5 account=5/5 shipping=5/5 security=0/5")
    print(f"review diff: {len(regressions)} regressions; first={regressions[0][0]}; improvements={len(improvements)}")
    print(f"bootstrap 95% CI (seed 0; 1000 resamples): v1 overall [{v1_ci[0]:.2f},{v1_ci[1]:.2f}]; v2 security [{v2_ci[0]:.2f},{v2_ci[1]:.2f}]")
    print("suite result: v1 PASS; v2 FAIL (security regression); invented stand-in data only")
    raise SystemExit(1)
if __name__=="__main__": main()
