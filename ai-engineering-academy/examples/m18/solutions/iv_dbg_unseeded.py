"""Symptom: the same eval prints a different accuracy on every run (sample not fixed)."""
import numpy as np


def run_once(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 2, 32).mean()


print("run 1 accuracy:", f"{run_once(1):.3f}")
print("run 2 accuracy:", f"{run_once(3):.3f}")
print("run 3 accuracy:", f"{run_once(1):.3f}")
print("symptom: same code, same data, different scores; only the repeated seed repeats")
print("fix: seed every random draw, record the seed in the report, re-run before believing a diff")
