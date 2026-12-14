"""
bg_crashtest: what happens to work-in-progress when the process dies.

Two ways to run "work after the HTTP response", crashed on purpose:

  1. FASTAPI BackgroundTasks: the task is a function call queued in THIS process's memory.
     Crash the process after the response and the task is gone - nobody ever runs it, nothing
     records that it should run, and the client's upload must be repeated.

  2. A JOB TABLE (the pattern apps/bg_ingestion_api.py implements): the work is a ROW in
     SQLite before the 202 is sent. Crash the process and the row is still there; ANY process
     that opens the database (here: this script, a different process than the one that
     received the upload) picks the job up and finishes it.

This script is its own child: MODE=crash_bg / MODE=crash_job child runs are spawned from main()
with sys.executable, talk to 127.0.0.1 only (uvicorn on a free port for part 1, TestClient
in-process for part 2), and exit hard with os._exit() - the crash we are studying.

Run from examples/m16:   python bg_crashtest.py
"""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "apps"))

MODE = os.environ.get("MODE", "main")
DEMO_DIR = HERE / "data" / "bg_crashtest"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
RESULT_FILE = DEMO_DIR / "task_done.txt"
JOB_DB = DEMO_DIR / "crash_job.db"
JOB_STORE = DEMO_DIR / "crash_store"
DOC_TEXT = "Meridian retry timing: a declined recurring charge is retried 3 times over 5 days."


def _bg_task_app():
    """A tiny app whose one route accepts work as a FastAPI BackgroundTask."""
    from fastapi import BackgroundTasks, FastAPI

    app = FastAPI()

    def slow_ingest(text: str):
        time.sleep(0.2)                      # the ingestion work (deliberately slow, on purpose)
        RESULT_FILE.write_text(text, encoding="utf-8")

    @app.post("/ingest-inline")
    def ingest_inline(text: str, background: BackgroundTasks):
        background.add_task(slow_ingest, text)
        return {"accepted": True}            # the response does NOT wait for slow_ingest

    return app


def crash_backgroundtasks_child():
    """Child: start a real server on 127.0.0.1, POST, then die before the task finishes."""
    import httpx
    import uvicorn

    config = uvicorn.Config(_bg_task_app(), host="127.0.0.1", port=0, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5.0
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.01)
    url = f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    t0 = time.perf_counter()
    reply = httpx.post(f"{url}/ingest-inline", params={"text": "ticket digest"}, timeout=5.0)
    response_s = time.perf_counter() - t0
    print(f"child: POST answered 200 in {response_s * 1000:.0f} ms "
          f"(the response left BEFORE the 0.2 s task: {response_s < 0.15})", flush=True)
    os._exit(0)                              # the crash: process dies, task never wrote the file


def crash_jobtable_child():
    """Child: submit a document through the job-table API, get the 202, then die at once."""
    from fastapi.testclient import TestClient
    from bg_ingestion_api import create_app, FakeClock

    app = create_app(JOB_DB, JOB_STORE, now=FakeClock(), start_worker=False)
    with TestClient(app) as client:
        files = {"file": ("crash-doc.md", DOC_TEXT.encode("utf-8"), "text/markdown")}
        reply = client.post("/documents", files=files, data={"doc_id": "crash-doc"})
        print(f"child: upload answered {reply.status_code} with body {reply.json()}", flush=True)
    os._exit(0)                              # the crash: the worker never saw this job


def main():
    print("bg_crashtest: what a crash does to work-in-progress (all on 127.0.0.1, offline)")
    env = dict(os.environ)

    print("\n1. FastAPI BackgroundTasks (work queued in the process's memory)")
    if RESULT_FILE.exists():
        RESULT_FILE.unlink()
    env["MODE"] = "crash_bg"
    import subprocess
    done = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                          env=env, capture_output=True, text=True, check=True)
    print("   " + done.stdout.strip().replace("\n", "\n   "))
    time.sleep(0.3)                           # give the (nonexistent) task every chance
    print(f"   after the crash, the background task's file exists: {RESULT_FILE.exists()}")
    print("   the work is lost: it lived in a thread of a dead process, and nothing says it ever existed")

    print("\n2. The same crash with a JOB TABLE (the work is a row in SQLite, not a thread)")
    for path in (JOB_DB,):
        if path.exists():
            path.unlink()
    env["MODE"] = "crash_job"
    done = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                          env=env, capture_output=True, text=True, check=True)
    print("   " + done.stdout.strip().replace("\n", "\n   "))
    from bg_ingestion_api import open_db, drain, search, GloveAverageEmbedder, FakeClock
    conn = open_db(JOB_DB)
    row = conn.execute("SELECT job_id, doc_id, status FROM jobs").fetchone()
    print(f"   the crashed process left a PERSISTED row: job {row['job_id']} doc={row['doc_id']}"
          f" status={row['status']}")
    print("   this (different) process now drains the queue:")
    drain(conn, GloveAverageEmbedder(), FakeClock())
    row = conn.execute("SELECT status, attempts, message FROM jobs").fetchone()
    print(f"   job finished by the new process: status={row['status']} attempts={row['attempts']}"
          f" message={row['message']}")
    hits = search(conn, GloveAverageEmbedder(), "declined recurring charge retried how many times", 2)
    print(f"   and the document is retrievable: top hit = {hits[0][1]}#{hits[0][2]}"
          f" ({len(hits[0][3].split())} words)")
    conn.close()
    print("\nthe difference is WHERE the work lives: a thread dies with the process; a row does not")


if __name__ == "__main__":
    if MODE == "crash_bg":
        crash_backgroundtasks_child()
    elif MODE == "crash_job":
        crash_jobtable_child()
    else:
        main()
