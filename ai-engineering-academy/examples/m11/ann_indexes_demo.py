"""Exact and approximate vector search experiments; one-thread deterministic setup."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import time
import numpy as np
import faiss


def recall_at_k(expected, actual, k):
    expected_set = set(int(x) for x in expected[:k])
    actual_set = set(int(x) for x in actual[:k])
    return len(expected_set & actual_set) / k


def tiny_kmeans(points, centers, rounds=4):
    """A tiny teaching k-means-style loop with fixed initial centers."""
    centers = np.asarray(centers, dtype=np.float64).copy()
    for _ in range(rounds):
        labels = np.argmin(((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2), axis=1)
        for j in range(len(centers)):
            members = points[labels == j]
            if len(members):
                centers[j] = members.mean(axis=0)
    labels = np.argmin(((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2), axis=1)
    return centers, labels


def hand_cluster_demo():
    points = np.array([[0.0, 0.0], [0.2, 0.1], [0.4, 0.0], [0.1, 0.3],
                       [5.0, 5.0], [5.2, 5.1], [5.4, 5.0], [5.1, 5.3],
                       [10.0, 0.0], [10.2, 0.1], [10.4, 0.0], [10.1, 0.3]])
    centers, labels = tiny_kmeans(points, [[0, 0], [5, 5], [10, 0]])
    print("12 hand-sized points; start centers [0,0], [5,5], [10,0]")
    print(f"cluster centers={centers.round(2).tolist()}")
    print(f"cluster members={[np.flatnonzero(labels == j).tolist() for j in range(3)]}")
    query = np.array([0.15, 0.15])
    distances = np.linalg.norm(centers - query, axis=1)
    nearest_cluster = int(np.argmin(distances))
    print(f"query=[0.15,0.15] nearest cluster={nearest_cluster}; nprobe=1 visits members={[np.flatnonzero(labels == nearest_cluster).tolist()]}")


def benchmark():
    rng = np.random.default_rng(73)
    n, dim, nq, k = 20_000, 50, 100, 10
    xb = rng.normal(size=(n, dim)).astype(np.float32)
    xq = rng.normal(size=(nq, dim)).astype(np.float32)
    faiss.omp_set_num_threads(1)
    exact = faiss.IndexFlatIP(dim)
    exact.add(xb)
    dref, iref = exact.search(xq, k)
    print(f"FAISS {faiss.__version__}; random vectors N={n}; dimension={dim}; queries={nq}; k={k}; OMP threads=1")
    print("recall@k = (returned item ids shared with exact top k) / k; average across query rows")

    for nlist in (100,):
        quantizer = faiss.IndexFlatIP(dim)
        index = faiss.IndexIVFFlat(quantizer, dim, nlist, faiss.METRIC_INNER_PRODUCT)
        start_build = time.perf_counter()
        index.train(xb)
        index.add(xb)
        ivf_build_s = time.perf_counter() - start_build
        for nprobe in (1, 4, 16):
            index.nprobe = nprobe
            start = time.perf_counter()
            _, got = index.search(xq, k)
            elapsed = time.perf_counter() - start
            recall = float(np.mean([recall_at_k(iref[i], got[i], k) for i in range(nq)]))
            print(f"IVFFlat nlist={nlist} nprobe={nprobe:2d}: recall@10={recall:.4f}; query_ms_each={elapsed*1000/nq:.4f}; build_included=no")
        print(f"IVFFlat training+add build_seconds={ivf_build_s:.4f}; trained={index.is_trained}; ntotal={index.ntotal}")
        print(f"IVFFlat vector memory arithmetic={n*dim*4:,} bytes; excludes centroids and index overhead")

    for m in (16,):
        index = faiss.IndexHNSWFlat(dim, m, faiss.METRIC_INNER_PRODUCT)
        start_build = time.perf_counter()
        index.add(xb)
        build_s = time.perf_counter() - start_build
        for ef in (16, 64, 128):
            index.hnsw.efSearch = ef
            start = time.perf_counter()
            _, got = index.search(xq, k)
            elapsed = time.perf_counter() - start
            recall = float(np.mean([recall_at_k(iref[i], got[i], k) for i in range(nq)]))
            print(f"HNSW M={m} efSearch={ef:3d}: recall@10={recall:.4f}; query_ms_each={elapsed*1000/nq:.4f}; build_seconds={build_s:.4f}")

    flat_build = faiss.IndexFlatIP(dim)
    start_build = time.perf_counter()
    flat_build.add(xb)
    flat_build_s = time.perf_counter() - start_build
    start = time.perf_counter()
    _, got = flat_build.search(xq, k)
    elapsed = time.perf_counter() - start
    print(f"IndexFlatIP exact: recall@10=1.0000; query_ms_each={elapsed*1000/nq:.4f}; add_build_seconds={flat_build_s:.4f}")
    print(f"IndexFlatIP vector storage arithmetic: {n*dim*4:,} bytes ({n*dim*4/1_000_000:.1f} decimal MB), excluding index overhead")
    print("synthetic random data and author Mac only; timings and accuracy are not production claims")


def main():
    print("recall@3 hand check: exact={a,b,c}, approximate={b,c,d}; shared=2; recall=2/3")
    print(f"computed example={recall_at_k([1,2,3], [2,3,4], 3):.3f} (two shared out of three)")
    hand_cluster_demo()
    benchmark()


if __name__ == "__main__":
    main()
