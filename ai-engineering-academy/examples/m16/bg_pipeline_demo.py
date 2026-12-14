"""
bg_pipeline_demo: the load-bearing ideas of background ingestion, each demonstrated by a run.

Sections (Module 16, "Background jobs and document ingestion pipelines"):
  A. WHY INGESTION MUST NOT RUN INSIDE THE REQUEST - measured extraction+embed time for the
     real 6-page corpus PDF, and the arithmetic that kills a 400-page upload in-request.
  B. JOB STATES - one job walked through queued -> running -> retrying -> running -> succeeded,
     one poison file driven to the dead-letter state, one scanned PDF failed immediately.
  C. IDEMPOTENCY - the same file submitted twice: one job with the content-hash key; two jobs,
     duplicate chunks and a duplicated search hit without it.
  D. THE WORKER RACE - two workers, one queued job: the naive claim runs it twice; the guarded
     UPDATE ... WHERE status='queued' runs it once.
  E. PARTIAL FAILURE - a 7-document batch where the 7th is broken: what is committed.
  F. CHUNK SIZE - what the chunk_words/overlap_words knobs control, shown at both extremes.

Run from examples/m16:   python bg_pipeline_demo.py
Everything is offline and deterministic (injected clock, seeded hash order, no network).
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                       # so this runs from anywhere
sys.path.insert(0, str(HERE / "apps"))

from bg_ingestion_api import (                     # noqa: E402
    CHUNK_WORDS, IngestError, TransientIngestError, claim_next, chunk_text, clean_text,
    embed_chunk, extract_text, open_db, run_job, search, strip_md_header, submit_ingest,
    drain, delete_document, GloveAverageEmbedder,
)
from offline_rag.kb_loader import academy_root     # noqa: E402

ROOT = academy_root()
DEMO_DIR = HERE / "data" / "bg_pipeline_demo"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
EMBEDDER = GloveAverageEmbedder()


def fresh_db(name: str):
    path = DEMO_DIR / f"{name}.db"
    if path.exists():
        path.unlink()
    return path, open_db(path)


def tiny_doc(name: str, text: str) -> Path:
    """Write a small synthetic Markdown document for the demos (teaching input, invented content)."""
    path = DEMO_DIR / name
    path.write_text(text, encoding="utf-8")
    return path


class StepClock:
    """Deterministic clock: each call +1.0 (used through every demo so output never varies)."""

    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        self.t += 1.0
        return self.t


# ---------------------------------------------------------------- A. why not in the request

def section_a():
    print("A. WHY INGESTION MUST NOT RUN INSIDE THE REQUEST")
    print("   (measured on this machine, one run; your numbers will differ, the shape will not)")
    handbook = ROOT / "datasets" / "meridian_kb" / "pdf" / "handbook.pdf"
    t0 = time.perf_counter()
    text = clean_text(extract_text(handbook, display_name="handbook.pdf"))
    chunks = chunk_text(text)
    vectors = [embed_chunk(EMBEDDER, c) for c in chunks]
    slow_s = time.perf_counter() - t0
    print(f"   extract+chunk+embed of the 6-page handbook.pdf: {slow_s:.2f} s "
          f"({len(chunks)} chunks, {len(vectors)} vectors)")
    print(f"   per page: {slow_s / 6 * 1000:.0f} ms; extrapolated 400-page document by proportion:")
    print(f"   {slow_s / 6 * 400:.0f} s of work INSIDE one HTTP request (arithmetic, not a measurement)")
    clock = StepClock()
    db_path, conn = fresh_db("a")
    t0 = time.perf_counter()
    job = submit_ingest(conn, handbook, doc_id="handbook", title="handbook.pdf",
                        now=clock, store_dir=DEMO_DIR)
    fast_s = time.perf_counter() - t0
    print(f"   submit the same file as a JOB (store bytes + insert job row): {fast_s * 1000:.0f} ms"
          f" -> HTTP 202 Accepted, job_id={job['job_id']}")
    print("   the request is answered in milliseconds; the seconds of work happen in the worker")
    conn.close()


# ---------------------------------------------------------------- B. job states

def section_b():
    print("\nB. JOB STATES: queued running succeeded failed retrying dead")
    clock = StepClock()
    db_path, conn = fresh_db("b")
    flaky = tiny_doc("flaky.md", "# Flaky doc\n\nMeridian retries a recurring payment 3 times.")
    good = tiny_doc("good.md", "# Good doc\n\nAn approved refund returns to the original payment method.")
    scanned = ROOT / "datasets" / "meridian_kb" / "pdf" / "scanned_notice.pdf"
    jobs = [
        submit_ingest(conn, flaky, doc_id="flaky-doc", title="flaky.md", now=clock, store_dir=DEMO_DIR),
        submit_ingest(conn, good, doc_id="good-doc", title="good.md", now=clock, store_dir=DEMO_DIR),
        submit_ingest(conn, scanned, doc_id="scanned", title="scanned_notice.pdf", now=clock,
                      store_dir=DEMO_DIR),
    ]

    # a hook that makes 'flaky-doc' fail transiently twice, then succeed (fault injection, the
    # same pattern as examples/m10/apis_provider_demo.py's install_failure_once)
    flaky_failures = {"flaky-doc": 2}

    def hook(job, stage):
        left = flaky_failures.get(job["doc_id"], 0)
        if left > 0 and stage == "start":
            flaky_failures[job["doc_id"]] = left - 1
            raise TransientIngestError("simulated transient fault (a locked file, say)")

    for job in jobs:
        history = [job["status"]]
        row = job
        while True:
            row = claim_next(conn, clock)
            if row is None:
                break
            history.append("running")
            state = run_job(conn, row, EMBEDDER, failure_hook=hook, now=clock)
            history.append(state)
            if state not in ("retrying",):
                break
        final = conn.execute("SELECT * FROM jobs WHERE job_id=?", (job["job_id"],)).fetchone()
        print(f"   {final['doc_id']:<12} -> {' -> '.join(history)}"
              f"   attempts={final['attempts']}  message={final['message'] or 'none'}")
    print("   the state machine, not the HTTP request, owns the work: every transition is a row")
    conn.close()


# ---------------------------------------------------------------- C. idempotency

def section_c():
    print("\nC. IDEMPOTENCY: THE CONTENT HASH IS THE KEY")
    clock = StepClock()
    doc = tiny_doc("idem.md", "Invoices are due 15 calendar days after issue.")

    class CountingEmbedder:
        """Wraps the embedder to count embedding calls: one call = one chunk of paid work."""
        def __init__(self, inner):
            self.inner, self.calls = inner, 0
        def embed(self, text):
            self.calls += 1
            return self.inner.embed(text)

    for label, dedupe in (("WITH the content-hash key", True),
                          ("WITHOUT it (dedupe=False)", False)):
        counting = CountingEmbedder(EMBEDDER)
        db_path, conn = fresh_db("c_with" if dedupe else "c_without")
        j1 = submit_ingest(conn, doc, doc_id="invoice-doc", title="idem.md", now=clock,
                           store_dir=DEMO_DIR, dedupe=dedupe)
        j2 = submit_ingest(conn, doc, doc_id="invoice-doc", title="idem.md", now=clock,
                           store_dir=DEMO_DIR, dedupe=dedupe)
        drain(conn, counting, clock)
        ran = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='succeeded'").fetchone()[0]
        print(f"   {label}: two submissions -> job {j1['job_id']} and job {j2['job_id']}"
              f" ({'same job' if j1['job_id'] == j2['job_id'] else 'two jobs'}),"
              f" jobs that ran: {ran}, embedding calls: {counting.calls}")

    # And if the STORAGE layer is append-only too (a naive pipeline that never deletes old
    # chunks, just numbers new ones), the duplicates land in the index:
    db_path, conn = fresh_db("c_append")
    text = "Invoices are due 15 calendar days after issue."
    for no in (0, 1, 2):                      # the same upload appended three times
        conn.execute("INSERT INTO chunks(doc_id, chunk_no, text, vector) VALUES(?,?,?,?)",
                     ("invoice-doc", no, text, embed_chunk(EMBEDDER, text)))
    hits = search(conn, EMBEDDER, "when is an invoice due?", k=5)
    identical = sum(1 for _, d, _, t in hits if t == text)
    print(f"   an append-only store with 3 copies: search top-5 hits that are the SAME sentence: {identical}")
    print("   (the retrieval layer hands the model the same passage 3 times; the context window pays)")
    conn.close()


# ---------------------------------------------------------------- D. the worker race

def claim_naive(conn, clock, window_s: float):
    """The ANTI-PATTERN: SELECT the next job outside a transaction, then UPDATE without a guard.
    We widen the race window artificially (window_s) so it fires every run; in production the
    window is microseconds wide - and just as real."""
    row = conn.execute(
        "SELECT job_id FROM jobs WHERE status='queued' ORDER BY job_id LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    time.sleep(window_s)                     # the race window: both workers are here at once
    conn.execute(
        "UPDATE jobs SET status='running', attempts=attempts+1, started_epoch=? WHERE job_id=?",
        (clock(), row["job_id"]),
    )
    return row["job_id"]


def section_d():
    print("\nD. TWO WORKERS, ONE QUEUED JOB")
    for label, claimer, note in (
        ("naive SELECT-then-UPDATE", claim_naive, "no guard: both workers can pass through"),
        ("guarded claim_next", claim_next, "UPDATE ... WHERE status='queued': only one wins"),
    ):
        clock = StepClock()
        db_path, conn = fresh_db("d")
        doc = tiny_doc("race.md", "# Race doc\n\nOnly one worker should process this document.")
        submit_ingest(conn, doc, doc_id="race-doc", title="race.md", now=clock, store_dir=DEMO_DIR)
        claimed: dict[str, list] = {"A": [], "B": []}
        barrier = threading.Barrier(2)

        def work(worker):
            c = open_db(db_path)             # one connection per thread
            barrier.wait()                   # both workers look at the queue at the same instant
            got = claimer(c, clock, 0.02) if claimer is claim_naive else claimer(c, clock)
            if got is not None:
                claimed[worker].append(got if isinstance(got, int) else got["job_id"])
            c.close()

        threads = [threading.Thread(target=work, args=(w,)) for w in ("A", "B")]
        [t.start() for t in threads]
        [t.join() for t in threads]
        ran = [w for w, ids in claimed.items() if ids]
        status = conn.execute("SELECT status, attempts FROM jobs WHERE job_id=1").fetchone()
        print(f"   {label} ({note}):")
        print(f"     workers that ran job 1: {', '.join(ran) if ran else 'none'}"
              f"   job attempts now: {status['attempts']}"
              f"   status: {status['status']}")
        conn.close()


# ---------------------------------------------------------------- E. partial failure

def section_e():
    print("\nE. PARTIAL FAILURE: THE 7TH DOCUMENT OF A BATCH IS BROKEN")
    clock = StepClock()
    db_path, conn = fresh_db("e")
    texts = [
        ("batch-1.md", "Meridian invoices show the billing period, subtotal, tax amount and total."),
        ("batch-2.md", "A declined recurring charge is retried 3 times over 5 days."),
        ("batch-3.md", "Refund requests must be opened within 30 calendar days."),
        ("batch-4.md", "Named seats: Basic 12, Pro 40, Enterprise 250."),
        ("batch-5.md", "Attachments can be up to 25 MB each."),
        ("batch-6.md", "The status page shows current incidents."),
    ]
    for i, (name, text) in enumerate(texts, 1):
        submit_ingest(conn, tiny_doc(name, f"# Doc {i}\n\n{text}"), doc_id=f"batch-{i}",
                      title=name, now=clock, store_dir=DEMO_DIR)
    broken = DEMO_DIR / "batch-7.md"
    broken.write_text("", encoding="utf-8")   # the 7th upload is empty (or scanned): extraction fails
    submit_ingest(conn, broken, doc_id="batch-7", title="batch-7.md", now=clock, store_dir=DEMO_DIR)

    drain(conn, EMBEDDER, clock)
    print("   job table after draining the batch:")
    for row in conn.execute("SELECT doc_id, status, attempts, message FROM jobs ORDER BY job_id"):
        print(f"     {row['doc_id']:<10} {row['status']:<10} attempts={row['attempts']}"
              f" message={row['message'] or 'none'}")
    docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    print(f"   committed: {docs} documents, {chunks} chunks")
    print("   the 6 good documents are indexed and searchable NOW; the broken one failed alone")
    print("   (per-JOB atomicity: a failed job commits nothing, and takes nothing down with it)")
    conn.close()


# ---------------------------------------------------------------- F. chunk size extremes

def section_f():
    print(f"\nF. CHUNK SIZE: chunk_words={CHUNK_WORDS} (and its extremes), on MKB-030"
          f" (the ~2,000-word document whose answer is buried mid-text)")
    source = ROOT / "datasets" / "meridian_kb" / "MKB-030.md"
    text = clean_text(strip_md_header(source.read_text(encoding="utf-8")))
    question = "Who may request a workspace transfer and what confirms that it takes effect?"
    for label, size, overlap in (("too small (3 words)", 3, 0),
                                 ("teaching default", CHUNK_WORDS, 30),
                                 ("whole document", 10 ** 6, 0)):
        db_path, conn = fresh_db("f")
        chunks = chunk_text(text, size, overlap)
        for no, chunk in enumerate(chunks):
            conn.execute("INSERT INTO chunks(doc_id, chunk_no, text, vector) VALUES(?,?,?,?)",
                         ("MKB-001", no, chunk, embed_chunk(EMBEDDER, chunk)))
        hits = search(conn, EMBEDDER, question, 2)
        plural = "chunk" if len(chunks) == 1 else "chunks"
        print(f"   {label:<22} {len(chunks):>3} {plural}, top hit carries"
              f" {len(hits[0][3].split()) if hits else 0} words: "
              f"{(hits[0][3][:55] + '...') if hits else 'no hits'}")
        print(f"   {'':<22} the answer ('...only by the current workspace owner...') is in the top"
              f" hit: {bool(hits and 'only by the current workspace owner' in hits[0][3])}")
        conn.close()
    print("   too small -> a hit is a fragment that cannot answer; too big -> one hit is the whole")
    print("   document and the model pays for text it does not need. Measure on your own corpus.")


def main():
    print("bg_pipeline_demo: background ingestion, demonstrated (offline, deterministic)")
    section_a()
    section_b()
    section_c()
    section_d()
    section_e()
    section_f()
    print("\nall sections ran; no network, no key, no model download")


if __name__ == "__main__":
    main()
