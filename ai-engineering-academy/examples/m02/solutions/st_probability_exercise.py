import numpy as np
prevalence, sensitivity, fpr = .02, .90, .05
posterior = prevalence*sensitivity/(prevalence*sensitivity+(1-prevalence)*fpr)
print(f"bayes_posterior={posterior:.4f}")
print(f"natural_frequency=180/(180+490)={180/670:.4f}")
rng = np.random.default_rng(2026); n = 1_000_000
ill = rng.random(n)<prevalence
flag = np.where(ill,rng.random(n)<sensitivity,rng.random(n)<fpr)
print(f"simulation_posterior={(flag&ill).sum()/flag.sum():.4f}")
