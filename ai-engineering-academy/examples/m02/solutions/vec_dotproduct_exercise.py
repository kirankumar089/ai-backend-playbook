"""Reference: compare three query vectors with three document vectors."""
import numpy as np


def main():
    queries = np.array([[1.0, 0.0, 1.0], [0.0, 2.0, 1.0]])
    documents = np.array([[2.0, 0.0, 1.0], [0.0, 1.0, 2.0], [1.0, 3.0, 0.0]])
    scores = queries @ documents.T
    print("score shape:", scores.shape)
    print("scores:", scores.tolist())
    print("best document positions:", np.argmax(scores, axis=1).tolist())


if __name__ == "__main__":
    main()
