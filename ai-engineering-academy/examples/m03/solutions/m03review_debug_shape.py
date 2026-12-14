"""
Module 3 REVIEW (m03review) - debugging scenario 1: a shape mismatch that does not error.

    python solutions/m03review_debug_shape.py      (run from examples/m03)

THE BUG (both halves were taught in m03/numpy-broadcasting): an evaluation
script computes the mean squared error between predictions (n,) and targets
that arrived from a file as (n, 1). The subtraction silently broadcasts to an
(n, n) matrix, so the error looks suspiciously SMALL instead of raising. A
second script adds a per-column offset to a (5, 3) matrix using a (5,) vector -
that one fails loudly.

This is the REAL output of the broken code: run it and read the symptom below.
Deterministic; plain ASCII.
"""
import numpy as np

print("the setup: predictions shape (4,), targets read from a file as shape (4, 1)")
preds = np.array([10.0, 11.0, 12.0, 13.0])
targets = np.array([[10.5], [10.0], [13.5], [12.0]])     # one column from a csv read

print("the broken line:   mse = ((preds - targets) ** 2).mean()")
diff = preds - targets
print(f"    preds - targets has shape {diff.shape}   <- (4, 4), not (4,): every")
print("    prediction was compared with EVERY target, and the mean of 16 mostly-zero")
print("    squares diluted the 4 real errors")
mse_broken = (diff ** 2).mean()
print(f"    broken mse: {mse_broken}")

print()
print("the diagnosis: predict the shape BEFORE the values - right-align (4,) and")
print("(4, 1): 4 meets 1 -> stretch, 1 meets 4 -> stretch: (4, 4). The (n,) vector")
print("and the (n, 1) column are 'the same data' to you and DIFFERENT shapes to NumPy.")
print()
print("the fix: put both sides in the same shape before subtracting (ravel the column):")
targets_flat = targets.ravel()
mse_fixed = ((preds - targets_flat) ** 2).mean()
print(f"    targets.ravel() has shape {targets_flat.shape}; mse: {mse_fixed}")
assert mse_broken != mse_fixed

print()
print("the loud version (the same habit, catching it earlier):")
print("a (5, 3) feature matrix plus a (5,) per-row scale:")
features = np.arange(15, dtype=float).reshape(5, 3)
scale = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
try:
    _ = features + scale
    print("    no error?!")
except ValueError as exc:
    print("    the broken line: _ = features + scale")
    print(f"    ValueError: {exc}")
print("    -> NumPy right-aligns (5,) against (5, 3): 5 meets 3 -> no rule matches,")
print("       ValueError. Read the two shapes in the message back-to-front and ask")
print("       'which side did I mean to be the 5?' (here: scale.reshape(5, 1)).")
print()
print("prevention: after every reshape or file read, print .shape once. Shapes are")
print("part of the arithmetic: a silent (n, n) is worse than a loud ValueError, which")
print("is why np.broadcast_shapes exists (it asks the shape question without the math).")
