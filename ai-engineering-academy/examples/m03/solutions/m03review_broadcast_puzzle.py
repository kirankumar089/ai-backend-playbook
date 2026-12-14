"""
Module 3 REVIEW (m03review) - exercise 3: a broadcasting shape puzzle.

    python solutions/m03review_broadcast_puzzle.py      (run from examples/m03)

The exercise: PREDICT each result line before running this file - the shape,
and for the applied cases the numbers. The rules you need were taught in
m03/numpy-broadcasting: right-align the shapes, pad with 1s, each pair of
dimensions must be equal or 1, a 1 stretches. np.broadcast_shapes asks NumPy
the shape question without doing the arithmetic, exactly as the lesson did.

Deterministic: fixed arrays, plain ASCII, no randomness.
"""
import numpy as np

CASES = [
    ("(2, 3) + (3,)",      (2, 3), (3,)),
    ("(3,) + (3, 1)",      (3,),   (3, 1)),
    ("(2, 3) + (2,)",      (2, 3), (2,)),
    ("(2, 3) + (4, 1)",    (2, 3), (4, 1)),
    ("(1, 3) + (3, 1)",    (1, 3), (3, 1)),
    ("(2, 1, 3) + (4, 1)", (2, 1, 3), (4, 1)),
]

print("Part 1: predict the shape, then compare with the line below.")
print("(right-align, pad with 1, stretch the 1s)")
print()
for i, (label, left, right) in enumerate(CASES, start=1):
    try:
        shape = np.broadcast_shapes(left, right)
        print(f"  {i}. {label:<20} -> {shape}")
    except ValueError as exc:
        print(f"  {i}. {label:<20} -> FAIL: {str(exc)}")
print()
print("case 3 and 4 fail for different reasons: (2,) has 2 entries where the rows")
print("have 3, and (4, 1) has 4 rows where the matrix has 2 - a right-aligned 4")
print("never meets a 2.")

print()
print("Part 2: the silent outer-product trap, by hand.")
row = np.array([10, 20, 30])        # shape (3,)
col = np.array([1, 2, 3])           # shape (3,)  <- not (3, 1) yet
print(f"  row {row.tolist()} shape {row.shape} + col {col.tolist()} shape {col.shape}")
print(f"  -> result shape {np.broadcast_shapes(row.shape, col.reshape(3, 1).shape)}:")
outer = row + col.reshape(3, 1)
print(f"     {outer.tolist()}")
print("  the reshape(3, 1) turned a same-shape add into an OUTER add; if both sides")
print("  are (3,) you get [11, 22, 33], not a 3x3 grid.")

print()
print("Part 3: the applied one - centre a SQUARE matrix (where the trap is silent).")
matrix = np.arange(16, dtype=float).reshape(4, 4)
means = matrix.mean(axis=1)                     # each ROW's mean, shape (4,)
print(f"  matrix shape (4, 4); row means shape {means.shape}")
print(f"  matrix - means -> shape {np.broadcast_shapes(matrix.shape, means.shape)}"
      "  <- NO ERROR, but it subtracts each row's mean from the COLUMNS")
centered_bad = matrix - means
print(f"  row means of the 'centred' matrix: {np.round(centered_bad.mean(axis=1), 3).tolist()}"
      "  <- none of them is 0")
means = matrix.mean(axis=1, keepdims=True)      # shape (4, 1): a column of means
centered = matrix - means
print(f"  with keepdims=True: means shape {means.shape}; centered shape {centered.shape}")
assert np.allclose(centered, matrix - matrix.mean(axis=1).reshape(4, 1))
assert np.allclose(centered.mean(axis=1), 0.0)
print("  row means of the properly centred matrix: all 0 (asserted)")
print()
print("  first row by hand: [0, 1, 2, 3] - mean 1.5 -> [-1.5, -0.5, 0.5, 1.5]")
print(f"  numpy's first row : {centered[0].tolist()}")
print()
print("the takeaway: shapes are part of the arithmetic. Predict the shape first,")
print("then let NumPy run - a silent (n, n) is worse than a loud ValueError.")
