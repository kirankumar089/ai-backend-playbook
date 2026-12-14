"""
errors_api: production error handling for the Meridian service (offline stand-in).

What it teaches (Module 16, "Production error handling and reliability"):
  * ONE ERROR SHAPE. Every failure - ours or a dependency's - leaves the endpoint as the
    same stable body: {"error": {code, message, request_id, retryable}} (+ Retry-After
    when the answer is 429). A client learns ONE contract, not one per failure.
  * REQUEST IDS. A middleware stamps every request with an id, echoes it in the
    X-Request-Id response header, and every log line for that request carries it - the
    join key between "user saw an error" and "what happened in the server".
  * STRUCTURED LOGS + REDACTION. Logs are single-line JSON (ts, level, event,
    request_id, fields); a logging.Filter masks Authorization / api_key values
    BEFORE the line reaches any sink. Captured lines are asserted secret-free.
  * DEADLINE PROPAGATION. A request has a total budget (10 s taught here); each stage
    declares its planned duration and the budget is passed DOWN: the model call refuses
    work it cannot finish in its remaining share - before starting it. Simulated with a
    stage clock (planned durations), so it is deterministic and instant: no sleeps.
  * GRACEFUL DEGRADATION, DECIDED IN ADVANCE. When retrieval is down the service either
    fails loudly (503 retrieval_unavailable) or answers without context and SAYS SO
    (200, degraded=true, the assistant's own refusal as the answer). Both modes are
    implemented and tested; the choice is policy, not accident.
  * HEALTH vs READINESS. /health (liveness): the process is up - always 200 while the
    process runs. /ready: the DEPENDENCIES work (index has rows, model responds) -
    503 with named failing checks when they do not. Orchestrators route traffic by
    readiness, restart by liveness.
  * IDEMPOTENCY KEYS. POST /ask accepts an Idempotency-Key header: a retry with the
    same key and same body replays the stored response (no second model call, no double
    billing - the cost lesson's ledger is why that matters); same key with a different
    body is a 409 conflict.

Every failure below is INJECTED via knobs (no real network, no real provider); the
model is the offline_rag grounded stand-in; storage is stdlib sqlite3; the clock is
injected so logs and deadlines are deterministic.

What this is NOT: no distributed tracing, no retry storms/backoff wiring (client side:
the caching-rate-limits lesson), no circuit breakers, no alerting. See the lesson's
"not production-ready" callout.

Public surface (what the Module 16 project can reuse):
  AppError and subclasses, create_app, json_log, LOGS, REDACTING_FILTER, TOTAL_DEADLINE_S
"""
from __future__ import annotations

import hashlib
import itertools
import json
import logging
import re
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # so offline_rag imports, run from anywhere

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import numpy as np

from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.grounded_chat import GroundedAssistant
from offline_rag.kb_loader import load_docs

# ---------------------------------------------------------------- configuration

TOTAL_DEADLINE_S = 10.0        # the taught total request budget
RETRIEVAL_PLANNED_S = 0.4      # stage budgets the deadline is divided into
MODEL_PLANNED_S = 1.2
SLOW_MODEL_PLANNED_S = 12.0    # injected: a model that cannot fit its share

# ---------------------------------------------------------------- error taxonomy

class AppError(Exception):
    """One error shape for the whole service: code, message, status, retryable.

    `retryable` is the contract's most load-bearing field: it tells the client whether
    the SAME request may succeed later (504 deadline, 502 upstream, 429 rate limit,
    503 dependency down) or whether retrying is pointless (422 bad input, 409 conflict).
    """
    status = 500
    code = "internal"
    retryable = False

    def __init__(self, message: str, **details):
        super().__init__(message)
        self.message = message
        self.details = details


class RateLimitedError(AppError):
    status, code, retryable = 429, "rate_limited", True

    def __init__(self, retry_after_s: int):
        super().__init__(f"rate limited; retry after {retry_after_s}s", retry_after_s=retry_after_s)
        self.retry_after_s = retry_after_s


class UpstreamError(AppError):
    status, code, retryable = 502, "upstream_error", True


class UpstreamMalformedError(AppError):
    status, code, retryable = 502, "upstream_malformed", True


class UpstreamTruncatedError(AppError):
    """The provider's stream ended before its stop event: half an answer is not an
    answer. Fail (retryable) rather than return truncated text as if it were complete."""
    status, code, retryable = 502, "upstream_truncated", True


class DeadlineExceeded(AppError):
    status, code, retryable = 504, "deadline_exceeded", True


class RetrievalUnavailableError(AppError):
    status, code, retryable = 503, "retrieval_unavailable", True


class IdempotencyConflictError(AppError):
    status, code, retryable = 409, "idempotency_conflict", False


# ---------------------------------------------------------------- logging (JSON + redaction)

LOGS: list[str] = []          # every line the app logged, captured for the demos

class _CaptureHandler(logging.Handler):
    def emit(self, record):
        LOGS.append(record.getMessage())

# same character-class approach as the auth lesson's RedactingFilter: the class stops at
# the quote/comma, so masking a token inside a JSON line leaves the line valid JSON
_SECRET_PATTERNS = [
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1***"),
    (re.compile(r"(?i)(api[_-]?key[\"=:\s]+)[A-Za-z0-9._-]+"), r"\1***"),
]


class RedactingFilter(logging.Filter):
    """Mask secrets in log lines BEFORE any sink sees them (pattern from the auth lesson)."""

    def filter(self, record):
        msg = record.getMessage()
        for pattern, repl in _SECRET_PATTERNS:
            msg = pattern.sub(repl, msg)
        record.msg, record.args = msg, None
        return True


LOGGER = logging.getLogger("errors_api")
LOGGER.setLevel(logging.INFO)          # library defaults would drop .info() records
LOGGER.addFilter(RedactingFilter())
LOGGER.addHandler(_CaptureHandler())


def json_log(level: str, event: str, request_id: str, now: float, **fields) -> None:
    """One structured line: ts, level, event, request_id, then the event's fields."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "level": level,
           "event": event, "request_id": request_id}
    rec.update(fields)
    getattr(LOGGER, level)(json.dumps(rec, sort_keys=True))


# ---------------------------------------------------------------- the stand-in retrieval
# (copied from apps/cost_router_api.py so this app imports only offline_rag + stdlib;
# the ingestion lesson explains chunking, overlap and why headers are stripped)

CHUNK_WORDS = 120
OVERLAP_WORDS = 30

_HEADER_RE = re.compile(r"\A---\n.*?\n---\n", re.S)


def strip_md_header(text: str) -> str:
    return _HEADER_RE.sub("", text, count=1)


def clean_text(text: str) -> str:
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()


def chunk_text(text: str, size: int = CHUNK_WORDS, overlap: int = OVERLAP_WORDS) -> list[str]:
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i:i + size]) for i in range(0, max(1, len(words)), step)]


def build_index(conn: sqlite3.Connection, embedder) -> int:
    """Embed the Meridian Markdown corpus (32 docs). Returns the number of chunks."""
    conn.execute("DELETE FROM chunks")
    for doc in load_docs():                      # the 32 Markdown documents (offline_rag)
        text = clean_text(strip_md_header(doc["text"]))
        for chunk_no, piece in enumerate(chunk_text(text)):
            blob = np.asarray(embedder.embed(piece), dtype=np.float32).tobytes()
            conn.execute("INSERT INTO chunks(doc_id, chunk_no, text, vector) VALUES(?,?,?,?)",
                         (doc["doc_id"], chunk_no, piece, blob))
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]


def retrieve(conn: sqlite3.Connection, embedder, query: str, k: int = 3) -> list[str]:
    """Top-k passages by cosine (unit vectors, so a dot product is the cosine)."""
    q = np.asarray(embedder.embed(query), dtype=np.float32)
    rows = conn.execute("SELECT doc_id, chunk_no, text, vector FROM chunks").fetchall()
    scored = sorted(((float(np.frombuffer(r[3], dtype=np.float32) @ q), r[0], r[1], r[2])
                     for r in rows), reverse=True)
    return [f"[{d}#{no}] {t}" for _, d, no, t in scored[:k]]


# ---------------------------------------------------------------- idempotency store

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    doc_id   TEXT NOT NULL,
    chunk_no INTEGER NOT NULL,
    text     TEXT NOT NULL,
    vector   BLOB NOT NULL,
    PRIMARY KEY (doc_id, chunk_no)
);
CREATE TABLE IF NOT EXISTS idempotency (
    key        TEXT PRIMARY KEY,
    body_hash  TEXT NOT NULL,
    status     INTEGER NOT NULL,
    response   TEXT NOT NULL,
    request_id TEXT NOT NULL
);
"""


def open_db(db_path) -> sqlite3.Connection:
    path = Path(db_path)
    if path.parent and str(path.parent):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)  # TestClient runs endpoints in threads
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


# ---------------------------------------------------------------- the app

class AskBody(BaseModel):
    question: str


_REQ_SEQ = itertools.count(1)


def create_app(db_path, *, now: float | None = None, knobs: dict | None = None,
               degrade: bool = False, embedder=None):
    """Build the FastAPI app. `now` is injectable (deterministic log timestamps);
    `knobs` injects the failures the demos study; `degrade` chooses the retrieval-down
    policy (False = fail closed with 503, True = answer without context and say so)."""
    embedder = embedder or GloveAverageEmbedder()
    knobs = dict(knobs or {})
    now_fn = (lambda: time.time()) if now is None else (lambda: now)
    stage_clock = {"t": 0.0}                 # simulated stage clock: planned durations only
    conn = open_db(db_path)
    build_index(conn, embedder)
    calls = {"model": 0}                     # model-call counter: the double-billing proof

    app = FastAPI(title="errors_api", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def request_ids(request: Request, call_next):
        """Stamp every request with an id; echo it; log lines join on it."""
        rid = f"req-{next(_REQ_SEQ):04d}"
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-Id"] = rid
        return response

    def error_response(request: Request, exc: AppError):
        """THE one error shape: code, message, request_id, retryable (+ details)."""
        body = {"error": {"code": exc.code, "message": exc.message,
                          "request_id": request.state.request_id,
                          "retryable": exc.retryable, **exc.details}}
        headers = {"Retry-After": str(exc.retry_after_s)} if hasattr(exc, "retry_after_s") else None
        json_log("warning", "request_failed", request.state.request_id, now_fn(),
                 code=exc.code, status=exc.status)
        return JSONResponse(status_code=exc.status, content=body, headers=headers)

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        return error_response(request, exc)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        """Even 422 gets the stable shape: bad input is NOT retryable as-is."""
        return JSONResponse(status_code=422, content={"error": {
            "code": "bad_request", "message": "request body failed validation",
            "request_id": request.state.request_id, "retryable": False}})

    def check_deadline(stage: str, planned_s: float) -> float:
        """Deadline propagation, stage by stage: refuse work that cannot finish in the
        request's remaining budget BEFORE starting it. stage_clock["t"] is the request's
        elapsed time - it advances by PLANNED durations, so this is deterministic (no
        real waiting); a real service does the same arithmetic with wall-clock reads."""
        if stage_clock["t"] + planned_s > TOTAL_DEADLINE_S:
            raise DeadlineExceeded(f"stage '{stage}' cannot finish in time",
                                   stage=stage, planned_s=planned_s,
                                   remaining_s=round(TOTAL_DEADLINE_S - stage_clock["t"], 1))
        return planned_s

    def call_model(question: str, context: list[str] | None) -> dict:
        """The provider stand-in. It RECEIVES its deadline share and refuses work it
        cannot finish - that refusal IS deadline propagation. Injected failures stand in
        for the four ways a real provider fails: too slow, 429, 500, malformed JSON."""
        planned = SLOW_MODEL_PLANNED_S if knobs.get("model_slow") else MODEL_PLANNED_S
        stage_clock["t"] += check_deadline("model", planned)
        if knobs.get("model_429"):
            raise RateLimitedError(retry_after_s=30)
        if knobs.get("model_500"):
            raise UpstreamError("the provider answered 500 Internal Server Error")
        if knobs.get("model_malformed"):
            raise UpstreamMalformedError("the provider's JSON was truncated/malformed")
        if knobs.get("model_truncated"):
            raise UpstreamTruncatedError("the provider's stream ended before its stop event")
        calls["model"] += 1
        prompt = "Context:\n" + "\n".join(context or []) + f"\n\nQuestion: {question}"
        response = GroundedAssistant(threshold=1).messages_create(
            messages=[{"role": "user", "content": prompt}])
        return {"answer": response["content"][0]["text"], "usage": response["usage"]}

    @app.post("/ask")
    def ask(body: AskBody, request: Request):
        rid = request.state.request_id
        json_log("info", "ask_received", rid, now_fn(), question_len=len(body.question))
        stage_clock["t"] = 0.0

        # idempotency: same key + same body replays the stored response; same key with a
        # different body is a conflict (the client is reusing the key for new work)
        idem_key = request.headers.get("Idempotency-Key")
        if idem_key:
            body_hash = hashlib.sha256(body.question.encode()).hexdigest()
            row = conn.execute("SELECT * FROM idempotency WHERE key=?", (idem_key,)).fetchone()
            if row is not None:
                if row["body_hash"] != body_hash:
                    raise IdempotencyConflictError(
                        "this Idempotency-Key was used with a different request body",
                        key=idem_key)
                stored = json.loads(row["response"])
                json_log("info", "ask_replayed", rid, now_fn(), key=idem_key)
                return {**stored, "replayed": True, "request_id": rid}

        # stage 1: retrieval (the only stage that can degrade)
        stage_clock["t"] += check_deadline("retrieval", RETRIEVAL_PLANNED_S)
        context: list[str] | None
        if knobs.get("retrieval_down"):
            if not degrade:
                raise RetrievalUnavailableError("the retrieval index is unreachable")
            context = None                       # degraded: answer without context
        else:
            context = retrieve(conn, embedder, body.question)

        # stage 2: the model call (deadline already propagated into it)
        result = call_model(body.question, context)
        degraded = context is None
        if degraded:
            json_log("warning", "degraded_answer", rid, now_fn(), reason="retrieval_down")

        payload = {"answer": result["answer"], "usage": result["usage"],
                   "degraded": degraded, "replayed": False,
                   "request_id": rid, "model_calls_total": calls["model"]}
        json_log("info", "ask_completed", rid, now_fn(), degraded=degraded,
                 input_tokens=result["usage"]["input_tokens"],
                 output_tokens=result["usage"]["output_tokens"])
        if idem_key:                             # only successful responses are stored
            conn.execute("INSERT OR REPLACE INTO idempotency(key, body_hash, status, response,"
                         " request_id) VALUES(?,?,?,?,?)",
                         (idem_key, hashlib.sha256(body.question.encode()).hexdigest(), 200,
                          json.dumps(payload), rid))
            conn.commit()
        return payload

    @app.get("/health")
    def health():
        """Liveness: the process is up. Always 200 while this code runs at all."""
        return {"status": "ok"}

    @app.get("/ready")
    def ready():
        """Readiness: the DEPENDENCIES work. 503 with named checks when they do not -
        the orchestrator stops sending traffic here while /health stays 200."""
        n_rows = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        checks = [
            {"name": "index_rows", "ok": n_rows > 0, "detail": f"{n_rows} rows"},
            {"name": "model_responds", "ok": not knobs.get("model_500"),
             "detail": "last probe ok" if not knobs.get("model_500") else "provider erroring"},
        ]
        ok = all(c["ok"] for c in checks)
        return JSONResponse(status_code=200 if ok else 503,
                            content={"status": "ready" if ok else "not_ready", "checks": checks})

    return app


# ---------------------------------------------------------------- the run

def main():
    """Drive the service with FastAPI's TestClient; every number below is from a run."""
    from fastapi.testclient import TestClient

    work = Path(__file__).resolve().parent.parent / "data" / "errors_api"
    work.mkdir(parents=True, exist_ok=True)
    db_path = work / "errors.db"
    if db_path.exists():
        db_path.unlink()

    TEACH_NOW = 1900036800.0                 # 18 Mar 2030, 04:00 UTC - deterministic log ts
    app = create_app(db_path, now=TEACH_NOW)
    client = TestClient(app)

    print("errors_api: one error shape, request ids, deadlines, degradation, idempotency")
    print(f"(total deadline {TOTAL_DEADLINE_S} s; stage budgets retrieval {RETRIEVAL_PLANNED_S} s,"
          f" model {MODEL_PLANNED_S} s; failures are INJECTED knobs; all offline)\n")

    print("1. HEALTH vs READINESS: liveness is 'process up', readiness is 'dependencies up'")
    r = client.get("/health")
    print(f"   GET /health -> {r.status_code} {r.json()}   X-Request-Id: {r.headers.get('x-request-id')}")
    r = client.get("/ready")
    print(f"   GET /ready  -> {r.status_code} {r.json()['status']} "
          f"checks={[c['name'] for c in r.json()['checks']]}")
    conn = open_db(db_path)
    conn.execute("DELETE FROM chunks"); conn.commit()      # break the dependency
    r = client.get("/ready")
    failed = [c["name"] for c in r.json()["checks"] if not c["ok"]]
    print(f"   index emptied: GET /ready -> {r.status_code} {r.json()['status']} failing={failed}")
    print("   GET /health ->", client.get("/health").status_code,
          "(still 200: the process is alive; the ORCHESTRATOR stops routing by /ready)")
    build_index(conn, GloveAverageEmbedder())

    print("\n2. THE HAPPY PATH: one answer, one request id, and log lines that join on it")
    r = client.post("/ask", json={"question": "What is the refund request deadline?"})
    body = r.json()
    rid = r.headers.get("x-request-id")
    print(f"   POST /ask -> {r.status_code} model_calls={body['model_calls_total']} "
          f"degraded={body['degraded']}")
    print(f"   answer: {body['answer'][:64]}...")
    print(f"   X-Request-Id: {rid}   body.request_id: {body['request_id']} (same id)")
    lines = [ln for ln in LOGS if rid in ln]
    print(f"   log lines for this request: {len(lines)} (every one carries the request_id)")
    print(f"     {lines[-1][:100]}")

    print("\n3. IDEMPOTENCY: a retried POST is free; a reused key with new work is a conflict")
    hdr = {"Idempotency-Key": "k-001"}
    r1 = client.post("/ask", json={"question": "When does a session expire?"}, headers=hdr)
    n1 = r1.json()["model_calls_total"]
    r2 = client.post("/ask", json={"question": "When does a session expire?"}, headers=hdr)
    b2 = r2.json()
    print(f"   first  call -> {r1.status_code} model_calls_total={n1}")
    print(f"   retry (same key, same body) -> {r2.status_code} replayed={b2['replayed']} "
          f"model_calls_total={b2['model_calls_total']} (no second model call)")
    r3 = client.post("/ask", json={"question": "a DIFFERENT question"}, headers=hdr)
    print(f"   same key, different body -> {r3.status_code} "
          f"{r3.json()['error']['code']} retryable={r3.json()['error']['retryable']}")
    r4 = client.post("/ask", json={"question": "When does a session expire?"})
    print(f"   retry WITHOUT the key -> {r4.status_code} "
          f"model_calls_total={r4.json()['model_calls_total']} (the duplicate cost the key prevents)")

    print("\n4. THE ERROR CONTRACT: two of the injected failures, the shape every failure shares")
    slow = create_app(work / "slow.db", now=TEACH_NOW, knobs={"model_slow": True})
    r = TestClient(slow).post("/ask", json={"question": "What is the refund request deadline?"})
    e = r.json()["error"]
    print(f"   model that cannot fit its share -> {r.status_code} {e['code']} "
          f"retryable={e['retryable']} stage={e['stage']} planned={e['planned_s']}s "
          f"remaining={e['remaining_s']}s")
    print("   (the model REFUSED work it could not finish in its deadline share - propagation)")
    four = create_app(work / "four.db", now=TEACH_NOW, knobs={"model_429": True})
    r = TestClient(four).post("/ask", json={"question": "What is the refund request deadline?"})
    e = r.json()["error"]
    print(f"   provider 429 -> {r.status_code} {e['code']} retryable={e['retryable']} "
          f"Retry-After: {r.headers.get('retry-after')}s")
    assert all(k in r.json()["error"] for k in ("code", "message", "request_id", "retryable"))

    print("\n5. LOGS ARE JSON, AND SECRETS NEVER REACH THE SINK")
    json_log("info", "debug_probe", "req-0000", TEACH_NOW,
             authorization="Bearer sk-live-secret-123", note="should be masked")
    print(f"   {LOGS[-1]}")
    leaked = any("sk-live-secret-123" in ln for ln in LOGS)
    print(f"   raw secret anywhere in the captured logs: {leaked} (must be False)")
    print(f"   every captured line is still single-line, valid JSON: "
          f"{all(isinstance(json.loads(ln), dict) for ln in LOGS)}")

    print("\nno network, no real provider: failures are injected knobs, the model is a")
    print("scripted stand-in, and the failure matrix (6 ways) is printed by errors_gameday.py")


if __name__ == "__main__":
    main()
