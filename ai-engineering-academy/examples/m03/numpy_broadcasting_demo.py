"""Broadcasting, indexing, assembly, sorting, linear algebra, and pairwise distances."""
import time

import numpy as np


def broadcast_cases():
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


def pairwise_loop(rows):
    result = np.zeros((len(rows), len(rows)), dtype=np.float64)
    for i in range(len(rows)):
        for j in range(len(rows)):
            total = 0.0
            for k in range(len(rows[i])):
                difference = rows[i][k] - rows[j][k]
                total += difference * difference
            result[i, j] = total ** 0.5
    return result


def pairwise_broadcast(rows):
    differences = rows[:, np.newaxis, :] - rows[np.newaxis, :, :]
    return np.sqrt(np.sum(differences * differences, axis=2))


def main():
    print("Broadcast shape cases:")
    broadcast_cases()
    row = np.array([10, 20, 30])
    column = np.array([[1], [2], [3]])
    print("silent outer-add shape:", (row + column).shape)
    print("silent outer-add result:", (row + column).tolist())
    print("explicit row + column shapes:", row[np.newaxis, :].shape, column.shape)
    print("explicit outer-add:", (row[np.newaxis, :] + column).tolist())
    print("broadcast view shape:", np.broadcast_to(row, (2, 3)).shape)

    data = np.arange(12).reshape(3, 4)
    basic = data[:, 1:3]
    fancy = data[:, [1, 2]]
    print("source:", data.tolist())
    print("basic slice:", basic.tolist(), "shares:", bool(np.shares_memory(data, basic)))
    print("integer-array selection:", fancy.tolist(), "shares:", bool(np.shares_memory(data, fancy)))
    print("boolean selection:", data[data % 2 == 0].tolist())
    print("ix_ selection:", data[np.ix_([0, 2], [1, 3])].tolist())
    print("take_along_axis:", np.take_along_axis(data, np.argsort(data, axis=1)[:, :2], axis=1).tolist())
    print("stack shape:", np.stack([data[0], data[1]], axis=0).shape)
    print("concatenate shape:", np.concatenate([data[:1], data[1:]], axis=0).shape)
    print("split shapes:", [part.shape for part in np.split(data, 3, axis=0)])
    print("sort rows:", np.sort(np.array([[4, 1, 3], [2, 6, 5]]), axis=1).tolist())
    ordered = np.array([7, 2, 7, 1, 2])
    unique, counts = np.unique(ordered, return_counts=True)
    print("argsort indices:", np.argsort(ordered).tolist())
    print("unique values:", unique.tolist(), "counts:", counts.tolist())

    matrix = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    mean_without_keepdims = matrix.mean(axis=1)
    mean_with_keepdims = matrix.mean(axis=1, keepdims=True)
    centered = matrix - mean_with_keepdims
    print("means shape without keepdims:", mean_without_keepdims.shape)
    print("means shape with keepdims:", mean_with_keepdims.shape, "centered shape:", centered.shape)
    print("centered rows:", centered.tolist())

    left = np.array([[1.0, 2.0], [3.0, 4.0]])
    right = np.array([[5.0, 6.0], [7.0, 8.0]])
    print("left @ right:", (left @ right).tolist())
    print("transpose shape:", left.T.shape, "transpose:", left.T.tolist())
    print("norm of [3, 4]:", float(np.linalg.norm(np.array([3.0, 4.0]))))
    coefficients = np.array([[2.0, 1.0], [1.0, 3.0]])
    target = np.array([5.0, 7.0])
    solution = np.linalg.solve(coefficients, target)
    print("solve result:", solution.tolist(), "check:", np.allclose(coefficients @ solution, target))
    print("einsum: compact notation for combining indexed array values; optional, not needed here")

    tickets = np.array([
        [10.0, 20.0, 30.0], [12.0, 18.0, 33.0], [50.0, 12.0, 80.0],
        [8.0, 25.0, 29.0], [45.0, 15.0, 75.0],
    ])
    loop = pairwise_loop(tickets)
    vector = pairwise_broadcast(tickets)
    print("five-ticket loop distance matrix:", loop.round(3).tolist())
    print("five-ticket broadcast agrees:", bool(np.allclose(loop, vector)))
    print("five-ticket broadcast distance matrix:", vector.round(3).tolist())
    start = time.perf_counter()
    for _ in range(100):
        pairwise_loop(tickets)
    loop_seconds = time.perf_counter() - start
    start = time.perf_counter()
    for _ in range(100):
        pairwise_broadcast(tickets)
    vector_seconds = time.perf_counter() - start
    print(f"machine-specific timing for 100 repetitions: loops {loop_seconds:.6f} s; broadcasting {vector_seconds:.6f} s")


if __name__ == "__main__":
    main()
