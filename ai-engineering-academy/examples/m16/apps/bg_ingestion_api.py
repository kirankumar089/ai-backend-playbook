"""
bg_ingestion_api: a self-contained document-ingestion service with background jobs (a teaching toy).

What it teaches (Module 16, "Background jobs and document ingestion pipelines"):
  * Upload -> store the file -> create a JOB record -> 202 Accepted with a job id -> a worker
    does the work -> the client polls for status. The HTTP request never carries the slow work.
  * Job states: queued -> running -> succeeded | failed | retrying -> (retry) ... and dead
    (the dead-letter state) after max_attempts. Recorded in a SQLite JOB TABLE.
  * Idempotency: the sha256 of the file bytes is the idempotency key. Uploading the same file
    twice returns the SAME job, not a second one.
  * Atomic claim: a worker claims a job with one guarded UPDATE ... WHERE status='queued',
    so two workers can never run the same job.
  * Re-ingestion: same doc_id with new content -> version+1, chunks replaced in ONE transaction.
    A failed re-ingestion leaves the previous version intact.
  * Deletion (right-to-be-forgotten): chunks and vectors removed; a deleted document is no
    longer retrievable.

Storage: stdlib sqlite3. Vectors: GloVe stand-in embeddings (examples/offline_rag/embedders.py),
50 float32 numbers per chunk stored as a BLOB (200 bytes). Everything is offline.

What this is NOT: not production-ready. One process, one worker thread, a file-backed SQLite
database, no auth, no rate limits, no real queue. See the lesson's "not production-ready" list.

Public surface (what the Module 16 project can reuse):
  open_db, submit_ingest, claim_next, run_job, get_job, search, chunk_text, extract_text,
  delete_document, ingest_corpus, create_app, IngestError, TransientIngestError,
  STATES, ingest_store
"""
from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # so offline_rag imports, run from anywhere

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

import numpy as np

from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import extract_pdf

# ---------------------------------------------------------------- configuration

CHUNK_WORDS = 120      # a chunk carries at most this many words; controls how much context one
                       # retrieved piece gives the model. Too small -> a citation loses its
                       # sentence; too big -> the top-k results are mostly irrelevant text.
OVERLAP_WORDS = 30      # words repeated between neighbouring chunks, so a sentence split at a
                       # chunk boundary survives in one of the two copies. (Chunking is taught
                       # properly in m11/ingestion-chunking; this is deliberately the simplest
                       # version that works, and both knobs are measured in the lesson.)
MAX_ATTEMPTS = 3        # after this many attempts a job goes to the dead-letter state.
RETRY_DELAY_S = 0.05    # a teaching stand-in for exponential backoff (real value must be
                       # measured and jittered; see the m03 async lesson's arithmetic).
POLL_INTERVAL_S = 0.02  # how often the worker thread looks for the next queued job.

STATES = ("queued", "running", "succeeded", "failed", "retrying", "dead")

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(
  doc_id       TEXT PRIMARY KEY,
  title        TEXT NOT NULL,
  version      INTEGER NOT NULL DEFAULT 1,
  content_hash TEXT NOT NULL,
  chunk_count  INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS chunks(
  doc_id  TEXT NOT NULL,
  chunk_no INTEGER NOT NULL,
  text    TEXT NOT NULL,
  vector  BLOB NOT NULL,
  PRIMARY KEY (doc_id, chunk_no)
);
CREATE TABLE IF NOT EXISTS jobs(
  job_id         INTEGER PRIMARY KEY AUTOINCREMENT,
  kind           TEXT NOT NULL,            -- 'ingest'
  doc_id         TEXT NOT NULL,
  title          TEXT NOT NULL,
  source         TEXT NOT NULL,            -- path of the stored file
  content_hash   TEXT,                    -- the idempotency key (sha256); NULL = deduping off
  status         TEXT NOT NULL,            -- one of STATES
  attempts       INTEGER NOT NULL DEFAULT 0,
  progress       INTEGER NOT NULL DEFAULT 0,
  total          INTEGER NOT NULL DEFAULT 0,
  message        TEXT,                     -- result on success, reason on failure
  created_epoch  REAL NOT NULL,
  started_epoch  REAL,
  finished_epoch REAL
);
CREATE UNIQUE INDEX IF NOT EXISTS jobs_idem ON jobs(content_hash);
"""

# ---------------------------------------------------------------- errors


class IngestError(Exception):
    """A PERMANENT failure: retrying cannot fix it (a scanned PDF, a corrupt file)."""


class TransientIngestError(Exception):
    """A TEMPORARY failure: worth one more attempt (a locked file, a flaky dependency)."""


# ---------------------------------------------------------------- the clock (injectable for determinism)


class RealClock:
    def __call__(self):
        return time.time()


class FakeClock:
    """Steps by 1.0 per call, so runs print identical timestamps."""

    def __init__(self, start=1000.0):
        self.t = start

    def __call__(self):
        self.t += 1.0
        return self.t


# ---------------------------------------------------------------- storage helpers


def open_db(path) -> sqlite3.Connection:
    """One sqlite3 connection in autocommit mode; explicit BEGIN IMMEDIATE where needed."""
    conn = sqlite3.connect(str(path), timeout=5.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def get_job(conn, job_id) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()


# ---------------------------------------------------------------- the ingestion steps


def strip_md_header(text: str) -> str:
    """Drop a leading '---\\n...\\n---\\n' metadata block. Meridian's Markdown documents carry
    one (title, doc_id, version...); a real pipeline parses it into document FIELDS, which is
    what examples/offline_rag/kb_loader.py does. Here we only keep it out of the searchable
    text, so the index does not fill with words like 'doc_id'."""
    if text.startswith("---\n"):
        parts = text.split("---\n", 2)
        if len(parts) == 3:
            return parts[2]
    return text


def extract_text(path: Path, display_name: str = "") -> str:
    """Text out of a .pdf (pypdf) or a text/Markdown file. Raises IngestError on nothing."""
    suffix = path.suffix.lower()
    name = display_name or path.name
    if suffix == ".pdf":
        pages = extract_pdf(path)            # pypdf: one string per page, '' when there is no text layer
        text = "\n\n".join(pages)
    else:
        text = strip_md_header(path.read_text(encoding="utf-8"))
    if not text.strip():
        raise IngestError(
            f"extraction produced 0 characters from '{name}' "
            "(an empty file, or a scanned PDF with no text layer; OCR is not run here)"
        )
    return text


def clean_text(text: str) -> str:
    """Collapse runs of whitespace: PDF extraction leaves hard line breaks mid-sentence."""
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{2,}", "\n", text)).strip()


def chunk_text(text: str, chunk_words: int = CHUNK_WORDS, overlap_words: int = OVERLAP_WORDS) -> list[str]:
    """Fixed-size word windows with overlap. The simplest chunker that keeps a citation usable."""
    words = text.split()
    if not words:
        return []
    step = max(1, chunk_words - overlap_words)
    chunks = []
    i = 0
    while True:
        window = words[i : i + chunk_words]
        if window:
            chunks.append(" ".join(window))
        if i + chunk_words >= len(words):
            return chunks
        i += step


def embed_chunk(embedder, text: str) -> bytes:
    """The chunk's vector (50 float32 numbers) as a BLOB for SQLite."""
    return np.asarray(embedder.embed(text), dtype=np.float32).tobytes()


# ---------------------------------------------------------------- the job store


def submit_ingest(conn, source: Path, *, doc_id: str, title: str, now: Callable[[], float],
                  store_dir: Path, dedupe: bool = True) -> sqlite3.Row:
    """Store the file, then create the JOB record. The sha256 of the bytes is the idempotency key.

    The whole thing is ONE transaction: a crash between "file stored" and "job row created"
    would otherwise leave an orphan file nobody will ever process. Set dedupe=False to see
    what the key buys you: the same bytes then enqueue a SECOND job (the lesson measures the
    duplicate chunks that causes).
    """
    data = Path(source).read_bytes()
    content_hash = hashlib.sha256(data).hexdigest()
    stored = store_dir / f"{content_hash}{Path(source).suffix.lower()}"
    conn.execute("BEGIN IMMEDIATE")
    try:
        existing = conn.execute(
            "SELECT job_id, status FROM jobs WHERE content_hash=?", (content_hash,)
        ).fetchone() if dedupe else None
        if existing is not None:
            conn.execute("COMMIT")            # already submitted: same job, no duplicate
            return get_job(conn, existing["job_id"])
        if not stored.exists():
            store_dir.mkdir(parents=True, exist_ok=True)
            stored.write_bytes(data)          # content-addressed: the same bytes overwrite themselves
        conn.execute(
            "INSERT INTO jobs(kind, doc_id, title, source, content_hash, status, total, created_epoch)"
            " VALUES('ingest', ?, ?, ?, ?, 'queued', 0, ?)",
            (doc_id, title, str(stored), content_hash if dedupe else None, now()),
        )
        job_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return get_job(conn, job_id)


def claim_next(conn, now: Callable[[], float]) -> sqlite3.Row | None:
    """Claim the oldest queued or retrying job, ATOMICALLY.

    The load-bearing line is the guard in the UPDATE: '... WHERE job_id=? AND status='queued''.
    Two workers may both read the same job id; only one UPDATE can match, because the first
    one to commit has already changed the status. The loser's UPDATE touches 0 rows and it
    backs off. Without the status guard both workers run the job (the lesson demonstrates this).
    """
    conn.execute("BEGIN IMMEDIATE")          # serialise writers for the read-then-update pair
    try:
        row = conn.execute(
            "SELECT job_id FROM jobs WHERE status IN ('queued','retrying') ORDER BY job_id LIMIT 1"
        ).fetchone()
        if row is None:
            conn.execute("COMMIT")
            return None
        cur = conn.execute(
            "UPDATE jobs SET status='running', attempts=attempts+1, started_epoch=?"
            " WHERE job_id=? AND status IN ('queued','retrying')",
            (now(), row["job_id"]),
        )
        if cur.rowcount != 1:                 # another worker won the race: back off cleanly
            conn.execute("ROLLBACK")
            return None
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return get_job(conn, row["job_id"])


def _replace_chunks(conn, doc_id: str, title: str, chunks: list[str], embedder) -> int:
    """Swap in a new version of a document's chunks in ONE transaction.

    A reader either sees all old chunks or all new ones, never a mix and never an empty
    index. If this raises anywhere before COMMIT, the old version stays intact.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        old_version = conn.execute(
            "SELECT version FROM documents WHERE doc_id=?", (doc_id,)
        ).fetchone()
        version = 1 if old_version is None else old_version["version"] + 1
        conn.execute("DELETE FROM chunks WHERE doc_id=?", (doc_id,))
        for no, text in enumerate(chunks):
            conn.execute(
                "INSERT INTO chunks(doc_id, chunk_no, text, vector) VALUES(?, ?, ?, ?)",
                (doc_id, no, text, embed_chunk(embedder, text)),
            )
        conn.execute(
            "INSERT INTO documents(doc_id, title, version, content_hash, chunk_count)"
            " VALUES(?, ?, ?, ?, ?)"
            " ON CONFLICT(doc_id) DO UPDATE SET title=excluded.title, version=excluded.version,"
            " content_hash=excluded.content_hash, chunk_count=excluded.chunk_count",
            (doc_id, title, version, "n/a", len(chunks)),
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return version


def run_job(conn, job, embedder, failure_hook: Callable | None = None,
            now: Callable[[], float] = RealClock()) -> str:
    """Do the work of one ingest job. Returns the terminal state: succeeded | failed | dead.

    failure_hook(job, stage) lets a test inject a fault, exactly the way examples/m10's
    apis_provider_demo.py injects failures into FakeServer.
    """
    doc_id, source = job["doc_id"], Path(job["source"])
    try:
        if failure_hook is not None:
            failure_hook(job, "start")
        text = clean_text(extract_text(source, display_name=job["title"] or doc_id))
        if failure_hook is not None:
            failure_hook(job, "extracted")
        chunks = chunk_text(text)
        conn.execute("UPDATE jobs SET total=?, progress=? WHERE job_id=?", (len(chunks), 0, job["job_id"]))
        for i, chunk in enumerate(chunks):
            embed_chunk(embedder, chunk)      # the expensive step: compute first ...
            conn.execute("UPDATE jobs SET progress=? WHERE job_id=?", (i + 1, job["job_id"]))
        if failure_hook is not None:
            failure_hook(job, "embedded")
        version = _replace_chunks(conn, doc_id, job["title"], chunks, embedder)
        _finish(conn, job, "succeeded", f"indexed as v{version}: {len(chunks)} chunk(s)", now)
        return "succeeded"
    except IngestError as exc:                # permanent: fail immediately, burn no retries
        _finish(conn, job, "failed", str(exc), now)
        return "failed"
    except (TransientIngestError, Exception) as exc:   # noqa: B014 - teaching: treat the rest as transient
        if job["attempts"] >= MAX_ATTEMPTS:
            _finish(conn, job, "dead", f"dead letter after {job['attempts']} attempts: {exc}", now)
            return "dead"
        conn.execute(
            "UPDATE jobs SET status='retrying', message=? WHERE job_id=?", (str(exc), job["job_id"])
        )
        return "retrying"


def _finish(conn, job, status, message, now):
    conn.execute(
        "UPDATE jobs SET status=?, message=?, finished_epoch=? WHERE job_id=?",
        (status, message, now(), job["job_id"]),
    )


def delete_document(conn, doc_id: str) -> int:
    """Right-to-be-forgotten: remove the chunks and vectors in one transaction. Returns rows gone."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        gone = conn.execute("DELETE FROM chunks WHERE doc_id=?", (doc_id,)).rowcount
        conn.execute("DELETE FROM documents WHERE doc_id=?", (doc_id,))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return gone


# ---------------------------------------------------------------- search (brute force, on purpose)


def search(conn, embedder, query: str, k: int = 5) -> list[tuple[float, str, int, str]]:
    """Top-k chunks by cosine similarity. Brute force over the whole table: exact, and simple
    enough to see. An approximate index (m11/vector-search, m11/vector-databases) trades recall
    for speed; at this corpus size the difference does not matter, so we keep it exact."""
    rows = conn.execute("SELECT doc_id, chunk_no, text, vector FROM chunks ORDER BY doc_id, chunk_no").fetchall()
    if not rows:
        return []
    q = np.asarray(embedder.embed(query), dtype=np.float32)
    q = q / (np.linalg.norm(q) or 1.0)
    matrix = np.vstack([np.frombuffer(r["vector"], dtype=np.float32) for r in rows])
    scores = matrix @ q                     # unit vectors: the dot product IS the cosine
    order = np.argsort(-scores)[:k]
    return [(float(scores[i]), rows[i]["doc_id"], rows[i]["chunk_no"], rows[i]["text"]) for i in order]


# ---------------------------------------------------------------- the worker


def worker_loop(db_path, store_dir, embedder, stop_event, failure_hook=None, now=None):
    """The worker thread body: claim -> run -> repeat. Survives the app: it is just a loop
    over the job table, so a restarted process picks up the jobs a crashed process left."""
    now = now or RealClock()
    while not stop_event.is_set():
        conn = open_db(db_path)
        try:
            job = claim_next(conn, now)
        finally:
            conn.close()
        if job is None:
            stop_event.wait(POLL_INTERVAL_S)
            continue
        conn = open_db(db_path)
        try:
            state = run_job(conn, job, embedder, failure_hook=failure_hook, now=now)
        finally:
            conn.close()
        if state == "retrying":
            stop_event.wait(RETRY_DELAY_S)   # teaching stand-in for backoff; see RETRY_DELAY_S


# ---------------------------------------------------------------- the FastAPI app


class IngestStore:
    """Everything a process needs to run the ingestion pipeline against one database."""

    def __init__(self, db_path, store_dir, embedder=None, now=None, failure_hook=None):
        self.db_path = Path(db_path)
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder or GloveAverageEmbedder()
        self.now = now or RealClock()
        self.failure_hook = failure_hook
        self._local = threading.local()

    def conn(self):
        """One connection per thread: sqlite3 connections are not safe to share."""
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = open_db(self.db_path)
            self._local.conn = conn
        return conn


def create_app(db_path, store_dir, *, embedder=None, now=None, failure_hook=None,
               start_worker=True) -> FastAPI:
    """Build the FastAPI app. `now` is injectable so captured runs print identical timestamps."""
    store = IngestStore(db_path, store_dir, embedder=embedder, now=now, failure_hook=failure_hook)
    app = FastAPI(title="bg_ingestion_api (teaching toy)")
    app.state.store = store
    stop_event = threading.Event()
    app.state.stop_event = stop_event

    @app.on_event("startup")
    def _start():
        if start_worker:
            app.state.worker = threading.Thread(
                target=worker_loop,
                args=(store.db_path, store.store_dir, store.embedder, stop_event,
                      store.failure_hook, store.now),
                daemon=True,
            )
            app.state.worker.start()

    @app.on_event("shutdown")
    def _stop():
        stop_event.set()
        if getattr(app.state, "worker", None) is not None:
            app.state.worker.join(timeout=2.0)

    @app.post("/documents")
    async def upload_document(
        file: UploadFile = File(...), doc_id: str = Form(default=""), title: str = Form(default="")
    ):
        """Upload a document: store the bytes, create the job, return 202 Accepted with the job id.
        The response is FAST because nothing slow happens in the request."""
        data = await file.read()
        if not data:
            raise HTTPException(status_code=422, detail="empty upload")
        doc_id = doc_id or Path(file.filename or "upload").stem
        title = title or doc_id
        tmp = store.store_dir / f"upload-{hashlib.sha256(data).hexdigest()[:16]}{Path(file.filename or '.txt').suffix}"
        tmp.write_bytes(data)
        job = submit_ingest(store.conn(), tmp, doc_id=doc_id, title=title, now=store.now,
                            store_dir=store.store_dir)
        return JSONResponse(
            status_code=202,
            headers={"Location": f"/jobs/{job['job_id']}"},
            content={"job_id": job["job_id"], "status": job["status"], "document": doc_id},
        )

    @app.get("/jobs/{job_id}")
    def job_status(job_id: int):
        job = get_job(store.conn(), job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="no such job")
        return {k: job[k] for k in
                ("job_id", "kind", "doc_id", "status", "attempts", "progress", "total", "message")}

    @app.get("/documents/{doc_id}")
    def document(doc_id: str):
        row = store.conn().execute(
            "SELECT doc_id, title, version, chunk_count FROM documents WHERE doc_id=?", (doc_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="no such document")
        return dict(row)

    @app.delete("/documents/{doc_id}")
    def remove_document(doc_id: str):
        gone = delete_document(store.conn(), doc_id)
        if gone == 0:
            raise HTTPException(status_code=404, detail="no such document")
        return {"deleted": doc_id, "chunks_removed": gone}

    @app.get("/search")
    def do_search(q: str, k: int = 5):
        hits = search(store.conn(), store.embedder, q, k)
        return {"query": q, "hits": [
            {"score": round(s, 3), "doc_id": d, "chunk_no": c, "text": t[:160]} for s, d, c, t in hits
        ]}

    return app


# ---------------------------------------------------------------- corpus ingestion + self-demonstration main


def ingest_corpus(conn, store_dir, root, now) -> list[sqlite3.Row]:
    """Submit every corpus Markdown document and PDF through the SAME path an upload takes."""
    root = Path(root)
    jobs = []
    for path in sorted((root / "datasets" / "meridian_kb").glob("MKB-*.md")):
        jobs.append(submit_ingest(conn, path, doc_id=path.stem, title=path.name, now=now,
                                  store_dir=store_dir))
    for path in sorted((root / "datasets" / "meridian_kb" / "pdf").glob("*.pdf")):
        jobs.append(submit_ingest(conn, path, doc_id=path.stem, title=path.name, now=now,
                                  store_dir=store_dir))
    return jobs


def drain(conn, embedder, now, failure_hook=None, stop_event=None, budget_s=30.0):
    """Run every queued job to a terminal state. Used by main() and by tests that do not
    want to race the worker thread."""
    deadline = time.monotonic() + budget_s
    while time.monotonic() < deadline:
        job = claim_next(conn, now)
        if job is None:
            retrying = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status IN ('queued','retrying')"
            ).fetchone()[0]
            if retrying == 0:
                return
            time.sleep(RETRY_DELAY_S)
            continue
        state = run_job(conn, job, embedder, failure_hook=failure_hook, now=now)
        if state == "retrying":
            time.sleep(RETRY_DELAY_S)


def main():
    """End-to-end: ingest the whole Meridian corpus (32 Markdown + 4 PDFs) through the job
    pipeline, print the job table, search, delete a document, search again."""
    from offline_rag.kb_loader import academy_root

    root = academy_root()
    here = Path(__file__).resolve().parent.parent
    db_path = here / "data" / "bg_ingest_demo.db"
    store_dir = here / "data" / "bg_store"
    if db_path.exists():
        db_path.unlink()
    for old in store_dir.glob("*") if store_dir.exists() else []:
        old.unlink()
    clock = FakeClock()
    embedder = GloveAverageEmbedder()
    conn = open_db(db_path)

    jobs = ingest_corpus(conn, store_dir, root, clock)
    print(f"submitted {len(jobs)} jobs; statuses right after submission:")
    for status in STATES:
        n = conn.execute("SELECT COUNT(*) FROM jobs WHERE status=?", (status,)).fetchone()[0]
        if n:
            print(f"  {status}: {n}")
    print("(all 202 Accepted; the client polls /jobs/{id} for the rest)")

    drain(conn, embedder, clock)

    print("\njob table after the worker drained it (job_id doc_id status attempts progress/total -> message):")
    for job in conn.execute("SELECT * FROM jobs ORDER BY job_id"):
        line = (f"  {job['job_id']:>3} {job['doc_id']:<18} {job['status']:<10}"
                f" {job['attempts']} {job['progress']}/{job['total']}")
        if job["message"]:
            line += f" -> {job['message']}"
        print(line)

    ok = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='succeeded'").fetchone()[0]
    failed = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='failed'").fetchone()[0]
    total_chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    print(f"\n{succeeded_summary(conn)}: {ok} jobs succeeded, {failed} failed, "
          f"{total_chunks} chunks and vectors stored")

    print("\nsearch 'What is the refund request deadline?' (top 3):")
    for score, doc_id, no, text in search(conn, embedder, "What is the refund request deadline?", 3):
        print(f"  {score:.3f} {doc_id}#{no} {text[:70]}")

    print("\ndeleting MKB-001 (right-to-be-forgotten):")
    gone = delete_document(conn, "MKB-001")
    print(f"  removed {gone} chunks; documents row gone")
    hits = search(conn, embedder, "What is the refund request deadline?", 3)
    print(f"  same search now returns {len(hits)} hits for MKB-001: "
          f"{sum(1 for _, d, _, _ in hits if d == 'MKB-001')}")

    conn.close()


def succeeded_summary(conn) -> str:
    rows = conn.execute(
        "SELECT d.doc_id, d.version, d.chunk_count FROM documents d ORDER BY d.doc_id"
    ).fetchall()
    return f"{len(rows)} documents indexed"


if __name__ == "__main__":
    main()
