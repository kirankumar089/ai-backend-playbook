"""Which broadcasting cases produce shapes or raise ValueError in installed NumPy."""
import numpy as np

cases = [
    ("(3,) + (3,)", (3,), (3,)),
    ("(2, 3) + (3,)", (2, 3), (3,)),
    ("(2, 1) + (1, 3)", (2, 1), (1, 3)),
    ("(3,) + (3, 1)", (3,), (3, 1)),
    ("(2, 3) + ()", (2, 3), ()),
    ("(0, 3) + (1, 3)", (0, 3), (1, 3)),
    ("(2, 3) + (2,)", (2, 3), (2,)),
    ("(2, 3) + (4,)", (2, 3), (4,)),
    ("(3,) + (3, 2)", (3,), (3, 2)),
    ("(2, 3) + (4, 1)", (2, 3), (4, 1)),
    ("(1, 3) + (3, 1)", (1, 3), (3, 1)),
    ("(2, 1, 3) + (4, 1)", (2, 1, 3), (4, 1)),
]
for label, left_shape, right_shape in cases:
    try:
        shape = np.broadcast_shapes(left_shape, right_shape)
        print(f"{label} -> {shape}")
    except ValueError as exc:
        print(f"{label} -> FAIL: {str(exc)}")
