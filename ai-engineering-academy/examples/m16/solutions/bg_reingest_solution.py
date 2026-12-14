"""
bg_reingest_solution: reference solution for the background-ingestion exercise.

The exercise: using ONLY the app's HTTP API (no direct DB access), show that
  1. re-ingesting a CHANGED document creates version 2 and the index answers from v2;
  2. a re-ingestion that FAILS (the new file is a scanned PDF with no text layer) leaves
     version 2 fully intact - a reader never sees a missing or half-written index;
  3. deletion removes the document from retrieval immediately.

Run from examples/m16:   python solutions/bg_reingest_solution.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # examples/m16
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "apps"))

from fastapi.testclient import TestClient               # noqa: E402

from bg_ingestion_api import create_app, FakeClock      # noqa: E402
from offline_rag.kb_loader import academy_root          # noqa: E402

V1 = ("Meridian policy v1: refunds must be requested within 30 calendar days "
      "of the original charge.")
V2 = ("Meridian policy v2: refunds must be requested within 45 calendar days "
      "of the original charge, and need the invoice ID.")


def wait_terminal(client: TestClient, job_id: int, timeout_s: float = 5.0) -> dict:
    """Poll /jobs/{id} until the job leaves 'queued'/'running'/'retrying'."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        job = client.get(f"/jobs/{job_id}").json()
        if job["status"] not in ("queued", "running", "retrying"):
            return job
        time.sleep(0.02)
    raise TimeoutError(f"job {job_id} still running after {timeout_s}s")


def upload(client: TestClient, name: str, data: bytes, doc_id: str) -> dict:
    reply = client.post(
        "/documents",
        files={"file": (name, data, "application/octet-stream")},
        data={"doc_id": doc_id},
    )
    assert reply.status_code == 202, reply.text
    print(f"  upload {name} -> 202, job {reply.json()['job_id']}")
    return wait_terminal(client, reply.json()["job_id"])


def main():
    work = HERE / "data" / "bg_solution"
    work.mkdir(parents=True, exist_ok=True)
    db_path = work / "solution.db"
    if db_path.exists():
        db_path.unlink()
    app = create_app(db_path, work / "store", now=FakeClock())
    scanned = (academy_root() / "datasets" / "meridian_kb" / "pdf" / "scanned_notice.pdf").read_bytes()

    with TestClient(app) as client:
        print("1. ingest v1 of refund-policy")
        job = upload(client, "refund-policy.md", V1.encode("utf-8"), "refund-policy")
        print(f"  job 1: status={job['status']} message={job['message']}")
        doc = client.get("/documents/refund-policy").json()
        print(f"  document row: version={doc['version']} chunks={doc['chunk_count']}")
        hits = client.get("/search", params={"q": "when can I request a refund?", "k": 3}).json()["hits"]
        print(f"  search says: {hits[0]['doc_id']}#{hits[0]['chunk_no']} score={hits[0]['score']}"
              f" '{hits[0]['text'][:40]}...'")

        print("\n2. re-ingest a CHANGED refund-policy (v2: 45 days, invoice ID required)")
        job = upload(client, "refund-policy.md", V2.encode("utf-8"), "refund-policy")
        print(f"  job 2: status={job['status']} message={job['message']}")
        doc = client.get("/documents/refund-policy").json()
        print(f"  document row: version={doc['version']} chunks={doc['chunk_count']}")
        hits = client.get("/search", params={"q": "when can I request a refund?", "k": 3}).json()["hits"]
        print(f"  search says: {hits[0]['doc_id']}#{hits[0]['chunk_no']} score={hits[0]['score']}"
              f" '{hits[0]['text'][:40]}...'")
        print(f"  the 45-day sentence is served: {'45 calendar days' in hits[0]['text']},"
              f" the 30-day sentence is gone: {'30 calendar days' not in hits[0]['text']}")

        print("\n3. re-ingest a SCANNED PDF under the same doc_id (must fail, and change nothing)")
        job = upload(client, "refund-policy.pdf", scanned, "refund-policy")
        print(f"  job 3: status={job['status']} message={job['message']}")
        doc = client.get("/documents/refund-policy").json()
        print(f"  document row: version={doc['version']} chunks={doc['chunk_count']} (unchanged)")
        hits = client.get("/search", params={"q": "when can I request a refund?", "k": 3}).json()["hits"]
        print(f"  search still serves v2: {'45 calendar days' in hits[0]['text']}")
        print("  -> the chunk swap is ONE transaction: it commits, or nothing changes")

        print("\n4. delete refund-policy (right-to-be-forgotten)")
        gone = client.delete("/documents/refund-policy")
        print(f"  DELETE -> {gone.status_code} {gone.json()}")
        hits = client.get("/search", params={"q": "when can I request a refund?", "k": 3}).json()["hits"]
        from_here = [h for h in hits if h["doc_id"] == "refund-policy"]
        print(f"  search hits from the deleted document: {len(from_here)}")
        after = client.get("/documents/refund-policy")
        print(f"  GET /documents/refund-policy -> {after.status_code}")


if __name__ == "__main__":
    main()
