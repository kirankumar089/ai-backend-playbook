"""Reference: build ticket vectors using one explicit shared vocabulary."""
import numpy as np


def main():
    vocabulary = ["login", "invoice", "refund", "outage"]
    counts = np.array([[2, 0, 1, 0], [0, 3, 0, 0], [0, 1, 1, 2]])
    print("vocabulary:", vocabulary)
    print("matrix shape:", counts.shape)
    print("row 1:", counts[0].tolist())
    print("total counts per ticket:", counts.sum(axis=1).tolist())
    print("column totals per word:", counts.sum(axis=0).tolist())


if __name__ == "__main__":
    main()
