import numpy as np
from scipy.stats import binom, lognorm
p, n = 41/64, 64
se = (p*(1-p)/n)**0.5
print(f"accuracy=41/64={p:.4f} standard_error={se:.4f}")
print(f"normal_95_range={p-1.96*se:.3f}..{p+1.96*se:.3f}")
rng = np.random.default_rng(2026)
means = rng.binomial(1, p, size=(20000, n)).mean(axis=1)
print(f"sampling_means_trials={len(means)} mean={means.mean():.4f} sd={means.std(ddof=1):.4f}")
print(f"theoretical_mean={binom.mean(n,p):.4f} theoretical_se={binom.std(n,p)/n:.4f}")
latency = rng.lognormal(mean=1.0, sigma=1.0, size=20000)
print(f"lognormal_latency_median={np.median(latency):.2f} p95={np.percentile(latency,95):.2f} mean={latency.mean():.2f}")
print(f"bernoulli_question: correct=1 with p={p:.4f}, wrong=0 otherwise; binomial_count_expected={n*p:.1f}")
