"""Reference: debug a batch score shape by hand and in NumPy."""
import numpy as np


def main():
    queries = np.array([[1, 2, 3], [3, 2, 1]])
    docs = np.array([[1, 0, 1], [0, 1, 0], [2, 2, 2], [3, 0, 1]])
    print("queries:", queries.shape, "docs:", docs.shape, "docs.T:", docs.T.shape)
    result = queries @ docs.T
    print("result:", result.shape, result.tolist())


if __name__ == "__main__":
    main()
