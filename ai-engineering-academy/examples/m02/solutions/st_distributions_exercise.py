import numpy as np
p,n=.70,100
se=(p*(1-p)/n)**.5
print(f"accuracy=0.70 standard_error={se:.4f} normal_range={p-1.96*se:.3f}..{p+1.96*se:.3f}")
rng=np.random.default_rng(2026)
a=rng.binomial(1,p,size=(20000,n)).mean(axis=1)
print(f"trials={len(a)} mean={a.mean():.4f} sd={a.std(ddof=1):.4f}")
