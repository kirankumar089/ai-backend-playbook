"""Dot products, unit vectors, matrix multiplication, and failure cases."""
import time

import numpy as np


def cosine(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def score_loop(queries, documents):
    result = np.empty((len(queries), len(documents)))
    for i, query in enumerate(queries):
        for j, document in enumerate(documents):
            result[i, j] = sum(float(x) * float(y) for x, y in zip(query, document))
    return result


def main():
    a = np.array([1.0, 2.0, 3.0])
    b = np.array([4.0, 0.0, 2.0])
    print("by hand: [1, 2, 3] dot [4, 0, 2] = 1*4 + 2*0 + 3*2 = 10")
    print("NumPy dot:", float(a @ b))
    print("lengths:", float(np.linalg.norm(a)), float(np.linalg.norm(b)))
    print("cosine by formula:", cosine(a, b))

    short = np.array([1.0, 1.0])
    long = np.array([10.0, 10.0])
    print("same direction, raw dot changes with length:", float(short @ short), float(short @ long))
    print("unit vectors:", (short / np.linalg.norm(short)).tolist(), (long / np.linalg.norm(long)).tolist())
    print("cosine after unit normalization:", cosine(short, long))
    zero = np.zeros(2)
    with np.errstate(divide="ignore", invalid="ignore"):
        zero_score = cosine(zero, short)
    print("zero vector cosine result:", zero_score)
    print("zero cosine is finite:", bool(np.isfinite(zero_score)))

    queries = np.array([[1.0, 0.0, 1.0], [0.0, 2.0, 1.0]])
    docs = np.array([[2.0, 0.0, 1.0], [0.0, 1.0, 2.0], [1.0, 3.0, 0.0]])
    scores = queries @ docs.T
    print("queries shape:", queries.shape, "documents shape:", docs.shape)
    print("documents transpose shape:", docs.T.shape)
    print("batch scores shape:", scores.shape)
    print("batch raw-dot scores:", scores.tolist())
    print("top document index per query:", np.argmax(scores, axis=1).tolist())
    print("shape rule: (2, 3) @ (3, 3) -> (2, 3); each cell is one 3-number dot")
    print("multiply-add count for this batch:", queries.shape[0] * queries.shape[1] * docs.shape[0])
    print("near-tie example scores:", [1.0, 1.0 + 1e-15], "difference is below normal display precision")

    # Small timing demonstration: same answers, this laptop only, not a general benchmark.
    rng = np.random.default_rng(7)
    q = rng.random((80, 32))
    d = rng.random((120, 32))
    start = time.perf_counter()
    expected = score_loop(q, d)
    loop_s = time.perf_counter() - start
    start = time.perf_counter()
    actual = q @ d.T
    numpy_s = time.perf_counter() - start
    print("timing on author's Mac, 80 queries x 120 docs x 32 values:")
    print(f"Python loops {loop_s:.6f} s; NumPy matmul {numpy_s:.6f} s; agree {bool(np.allclose(expected, actual))}")


if __name__ == "__main__":
    main()
