"""Shape debugging examples with real NumPy errors."""
import numpy as np


def main():
    queries = np.array([[1, 0, 1], [0, 2, 1]])  # (2, 3): 2 queries, 3 values
    docs = np.array([[2, 0, 1], [0, 1, 2], [1, 3, 0]])  # (3, 3): 3 docs, 3 values
    print("debugging story: score 2 queries against 3 documents")
    print("queries:", queries.shape, "documents:", docs.shape)
    print("transpose documents:", docs.T.shape)
    print("queries @ documents.T:", (queries @ docs.T).shape)
    print("document-by-query result if transpose is forgotten:", (docs @ queries.T).shape)

    cases = [
        ("matmul mismatch", lambda: np.ones((2, 3)) @ np.ones((4, 2))),
        ("broadcast mismatch", lambda: np.ones((2, 3)) + np.ones((2,))),
        ("wrong axis", lambda: np.ones((2, 3)).sum(axis=2)),
    ]
    for name, operation in cases:
        try:
            operation()
        except (ValueError, np.exceptions.AxisError) as exc:
            print(f"{name}: {type(exc).__name__}: {exc}")

    v = np.array([10, 20, 30])
    column = v.reshape(3, 1)
    row = v.reshape(1, 3)
    print("same three values as (n,), (n,1), (1,n):", v.shape, column.shape, row.shape)
    print("axis 0 sum of [[1,2,3],[4,5,6]]:", np.array([[1, 2, 3], [4, 5, 6]]).sum(axis=0).tolist())
    print("axis 1 sum:", np.array([[1, 2, 3], [4, 5, 6]]).sum(axis=1).tolist())
    values = np.array([[1, 2, 3], [4, 5, 6]])
    print("row means keepdims false:", values.mean(axis=1).shape)
    print("row means keepdims true:", values.mean(axis=1, keepdims=True).shape)
    print("reshape 6 values to (2,3):", np.arange(6).reshape(2, 3).tolist())
    print("shape discipline: label axes, print shapes, check inner sizes, assert expected output")


if __name__ == "__main__":
    main()
