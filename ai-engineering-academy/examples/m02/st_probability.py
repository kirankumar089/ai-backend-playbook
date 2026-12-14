import numpy as np
from scipy.special import softmax
prevalence, sensitivity, fpr = .01, .90, .05
tp = prevalence * sensitivity
fp = (1-prevalence) * fpr
posterior = tp / (tp+fp)
print(f"bayes={tp:.4f}/({tp:.4f}+{fp:.4f})={posterior:.4f}")
print(f"natural_frequency=90_true_positive/(90+495_false_positive)={90/585:.4f}")
rng = np.random.default_rng(2026)
n = 1_000_000
ill = rng.random(n) < prevalence
test = np.where(ill, rng.random(n) < sensitivity, rng.random(n) < fpr)
found = int(test.sum()); true_found = int((test & ill).sum())
print(f"simulation_n={n} flagged={found} true_flagged={true_found} posterior={true_found/found:.4f}")
print(f"or_example=P(A or B), disjoint=.20+.30={.20+.30:.2f}; and_independent=.20*.30={.20*.30:.2f}")
print(f"not_example=1-P(A)=1-.20={1-.20:.2f}")
print(f"softmax=[0,1,2] -> {softmax([0,1,2]).round(3).tolist()}")
