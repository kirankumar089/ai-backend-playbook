"""A small file-backed vector store; intentionally not a production database."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import tempfile
import numpy as np


class MiniVectorStore:
    def __init__(self, dim):
        self.dim = dim
        self.rows = {}

    def add(self, item_id, vector, text, metadata):
        value = np.asarray(vector, dtype=np.float32)
        if value.shape != (self.dim,):
            raise ValueError(f"expected vector shape ({self.dim},), got {value.shape}")
        self.rows[item_id] = {"vector": value, "text": str(text), "metadata": dict(metadata)}

    def query(self, vector, k, where=None, filter_mode="pre"):
        q = np.asarray(vector, dtype=np.float32)
        if q.shape != (self.dim,):
            raise ValueError(f"expected vector shape ({self.dim},), got {q.shape}")
        candidates = list(self.rows.items())
        if where and filter_mode == "pre":
            candidates = [(key, row) for key, row in candidates if all(row["metadata"].get(a) == b for a, b in where.items())]
        scores = [(key, float(row["vector"] @ q), row) for key, row in candidates]
        scores.sort(key=lambda item: (-item[1], item[0]))
        if where and filter_mode == "post":
            scores = [item for item in scores[:k] if all(item[2]["metadata"].get(a) == b for a, b in where.items())]
        return [{"id": key, "score": score, "text": row["text"], "metadata": row["metadata"]}
                for key, score, row in scores[:k]]

    def delete(self, item_id):
        return self.rows.pop(item_id, None) is not None

    def persist(self, path):
        path = Path(path)
        ids = sorted(self.rows)
        vectors = np.vstack([self.rows[i]["vector"] for i in ids]) if ids else np.empty((0, self.dim), np.float32)
        np.save(path.with_suffix(".npy"), vectors)
        payload = [{"id": i, "text": self.rows[i]["text"], "metadata": self.rows[i]["metadata"]} for i in ids]
        path.with_suffix(".json").write_text(json.dumps({"dim": self.dim, "rows": payload}, ensure_ascii=True, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path):
        path = Path(path)
        info = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        vectors = np.load(path.with_suffix(".npy"), allow_pickle=False)
        store = cls(info["dim"])
        for i, item in enumerate(info["rows"]):
            store.add(item["id"], vectors[i], item["text"], item["metadata"])
        return store


def main():
    store = MiniVectorStore(3)
    store.add("policy-old", [0.9, 0.1, 0], "Old refund policy", {"team": "billing", "version": 1})
    store.add("policy-new", [0.8, 0.2, 0], "New refund policy", {"team": "billing", "version": 2})
    store.add("login", [0.1, 0.9, 0], "Login support", {"team": "identity", "version": 1})
    store.add("far-billing", [0.0, 0.2, 0.98], "Billing archive", {"team": "billing", "version": 0})
    store.add("identity-new", [0.0, 0.95, 0.31], "Identity refresh", {"team": "identity", "version": 2})
    store.add("billing-low", [0.0, 0.15, 0.99], "Billing archive low", {"team": "billing", "version": 0})
    store.add("identity-2", [0.0, 0.99, 0.14], "Identity support two", {"team": "identity", "version": 2})
    store.add("identity-3", [0.0, 0.98, 0.20], "Identity support three", {"team": "identity", "version": 2})
    q = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    print("unfiltered top-3: " + ", ".join(r["id"] for r in store.query(q, 3)))
    pre = store.query(q, 3, where={"team": "billing"}, filter_mode="pre")
    post = store.query(q, 3, where={"team": "billing"}, filter_mode="post")
    print("pre-filter top-3 among billing: " + ", ".join(r["id"] for r in pre))
    print("post-filter after global top-3: " + ", ".join(r["id"] for r in post))
    print(f"requested k=3, got={len(post)} after post-filter; several high-ranked other-team items leave zero billing hits")
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp) / "store"
        store.persist(base)
        loaded = MiniVectorStore.load(base)
        print(f"persist/reload: ids={sorted(loaded.rows)}; top-2={[r['id'] for r in loaded.query(q, 2)]}; files={[p.name for p in sorted(Path(temp).iterdir())]}")
        print(f"delete login={loaded.delete('login')}; remaining={len(loaded.rows)}")
        loaded.add("new", [0, 1, 0], "New document", {"team": "identity"})
        print(f"add new after reload={sorted(loaded.rows)}")

    try:
        store.add("bad", [1.0, 2.0], "wrong dim", {})
    except ValueError as exc:
        print(f"dimension guard: {exc}")
    print("MiniVectorStore is a teaching toy: no concurrent writers, transactions, auth, robust deletes, backup, or scale testing.")


if __name__ == "__main__":
    main()
