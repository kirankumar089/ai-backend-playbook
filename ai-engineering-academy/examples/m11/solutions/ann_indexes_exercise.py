"""Reference solution: compare brute-force and simple approximate retrieval."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np


def main():
    points = np.array([[1.0, 0.0], [0.8, 0.2], [0.0, 1.0], [-1.0, 0.0]], dtype=np.float32)
    query = np.array([1.0, 0.0], dtype=np.float32)
    exact = np.argsort(points @ query)[::-1][:2]
    approximate = np.array([0, 2])  # illustrative coarse partition visit, intentionally misses exact neighbor 1
    shared = len(set(exact) & set(approximate))
    print(f"exact_top2={exact.tolist()}; approximate_top2={approximate.tolist()}; recall@2={shared}/2={shared/2:.1f}")


if __name__ == "__main__":
    main()
