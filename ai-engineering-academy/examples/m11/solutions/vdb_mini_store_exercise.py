"""Exercise: implement and test a tiny file-backed vector store."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vdb_mini_store import MiniVectorStore
import numpy as np


def main():
    store = MiniVectorStore(3)
    store.add("a", [1, 0, 0], "refund", {"team": "billing"})
    store.add("b", [0, 1, 0], "password", {"team": "identity"})
    store.add("c", [0.8, 0.2, 0], "payment", {"team": "billing"})
    results = store.query(np.array([1, 0, 0], dtype=np.float32), 2, where={"team": "billing"})
    assert [r["id"] for r in results] == ["a", "c"]
    assert store.delete("b")
    assert len(store.rows) == 2
    print(f"filtered top-2={[r['id'] for r in results]}; deleted=b; remaining={sorted(store.rows)}")
    print("Assertions passed: ids, scores' order, filtering, and deletion.")


if __name__ == "__main__":
    main()
