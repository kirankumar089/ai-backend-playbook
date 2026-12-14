import numpy as np
from scipy.stats import binomtest, norm
n, a_only, b_only = 64, 9, 12
p = binomtest(b_only, a_only+b_only, .5).pvalue
pa, pb = 41/64, 44/64
z = (pb-pa)/((pa*(1-pa)/n + pb*(1-pb)/n)**.5)
p_unpaired = 2*norm.sf(abs(z))
print(f"paired_A_only={a_only} B_only={b_only} net={b_only-a_only} exact_p={p:.4f}")
print(f"unpaired_two_proportion_z={z:.3f} p={p_unpaired:.4f} (ignores pairing)")
for k in (41,44):
 ci = binomtest(k,n).proportion_ci(confidence_level=.95, method='wilson')
 print(f"wilson_{k}_of_64={ci.low:.3f}..{ci.high:.3f}")
rng = np.random.default_rng(2026)
hits = 0
for _ in range(20):
 aa = rng.binomial(1,.65,64); bb = rng.binomial(1,.65,64)
 discord = int(((aa==1)&(bb==0)).sum()); rev = int(((aa==0)&(bb==1)).sum())
 hits += binomtest(rev, discord+rev, .5).pvalue < .05
print(f"seeded_AA_runs=20 p_below_0.05={hits}")
# Paired alternative: B improves more cases than it harms, with discordance in 25%.
powered = []
for sample_n in (64, 256):
    rejects = 0
    for _ in range(1000):
        states = rng.choice(3, size=sample_n, p=[.75, .10, .15])
        a_bad = int((states == 1).sum()); b_bad = int((states == 2).sum())
        rejects += binomtest(b_bad, a_bad+b_bad, .5).pvalue < .05
    powered.append(rejects / 1000)
print(f"simulated_power_1000_trials_n64={powered[0]:.3f} n256={powered[1]:.3f}")
