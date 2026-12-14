"""
cost_router_api: per-tenant token accounting, model routing, and a budget gate (offline stand-in).

What it teaches (Module 16, "Model routing, token tracking and cost management"):
  * USAGE IS A RESPONSE FIELD, so cost is computable: the Anthropic shape is
    usage{input_tokens, output_tokens}; the OpenAI shape is usage{prompt_tokens,
    completion_tokens, total_tokens} (the stand-in implements both - see fakechat.py).
  * A LEDGER: every model call writes (tenant, model, input_tokens, output_tokens, mc_cost,
    date) to SQLite. "You cannot manage what you do not measure" is the whole lesson.
  * ESTIMATE BEFORE SEND: a GPT-2 tokenizer (examples/m09/data/gpt2_tokenizer.json) counts
    the prompt BEFORE the call, so a budget can be checked before money is spent; the real
    usage from the response is what the ledger records. Estimate and measurement DIFFER -
    that gap is measured, not assumed away.
  * TWO MODELS AND A ROUTER: "small" (top-3 context) and "large" (top-8) scripted stand-ins
    with INVENTED prices (MC per 1,000 tokens - input 0.2 / 1.0, output 1.0 / 3.0). The
    router policies: always-small, always-large, auto (escalate: small first, large on
    refusal). Prices and quality are TEACHING FABRICATIONS shaped like the real pattern
    (output costs more than input; big models cost multiples of small ones); they say
    nothing about any real provider.
  * A BUDGET GATE: per-tenant daily budget in MC. A request that would exceed it gets
    429 Too Many Requests with a Retry-After header (seconds until the daily window
    resets) - this service's own contract, chosen because the budget is a rate of spend.

Storage: stdlib sqlite3. Retrieval: the GloVe stand-in over the Meridian Markdown corpus
(chunking and search copied from apps/bg_ingestion_api.py so this app stays self-
contained; the ingestion lesson explains both). Everything offline, deterministic clock.

What this is NOT: no real pricing, no real models, no caching (that is the caching lesson),
no chargeback billing. See the lesson's "not production-ready" callout.

Public surface (what the Module 16 project can reuse):
  open_db, build_index, retrieve, ask_model, estimate_tokens, record_usage, spend_today,
  rollup, check_budget, policies, create_app, BudgetExceeded, MODELS, REFUSAL
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import time
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # so offline_rag imports, run from anywhere

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import numpy as np

from offline_llm.fakechat import count_tokens as stand_in_count_tokens
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.grounded_chat import REFUSAL, GroundedAssistant
from offline_rag.kb_loader import academy_root, load_docs

# ---------------------------------------------------------------- configuration

# INVENTED PRICES. "MC" is a made-up unit for this lesson ("meridian credits"): small
# 0.2 MC per 1,000 input tokens / 1.0 per 1,000 output; large 1.0 / 3.0. The shape mirrors
# the real pattern (output > input, large = multiple of small) so the arithmetic teaches
# the right instincts; the values themselves are fabrications, labelled as such everywhere.
MODELS = {
    "small": {"context_passages": 3, "rate_in": 0.2, "rate_out": 1.0,
              "label": "cheap stand-in: top-3 context"},
    "large": {"context_passages": 8, "rate_in": 1.0, "rate_out": 3.0,
              "label": "expensive stand-in: top-8 context"},
}

CHUNK_WORDS = 120
OVERLAP_WORDS = 30          # the same chunking knobs as the ingestion lesson

_TOK_PATH = academy_root() / "examples" / "m09" / "data" / "gpt2_tokenizer.json"
_tokenizer = None


def get_tokenizer():
    """Lazy-load the GPT-2 tokenizer once (3.5 MB; taught in m09/tokenization-bpe)."""
    global _tokenizer
    if _tokenizer is None:
        from tokenizers import Tokenizer
        _tokenizer = Tokenizer.from_file(str(_TOK_PATH))
    return _tokenizer


def estimate_tokens(text: str) -> int:
    """A realistic token count BEFORE the call, from a real BPE tokenizer (GPT-2's).

    The stand-in model's count_tokens() is a crude word/punctuation counter; the GPT-2
    tokenizer is what a real provider's count resembles. The two DISAGREE, and the
    lesson measures by how much - the estimate bounds the budget check, the response's
    usage field settles the ledger.
    """
    return len(get_tokenizer().encode(text).ids)


class BudgetExceeded(Exception):
    """The request would push today's spend over the tenant's daily budget.

    `retry_after_s` is how long until the daily window resets; the API turns it into the
    Retry-After header of a 429, so a well-behaved client backs off instead of retrying.
    """

    def __init__(self, retry_after_s: int, spend: float, budget: float, est_cost: float):
        self.retry_after_s = int(retry_after_s)
        self.spend, self.budget, self.est_cost = spend, budget, est_cost
        super().__init__(f"spend {spend:.3f} + est {est_cost:.3f} would exceed {budget:.3f}")


# ---------------------------------------------------------------- storage

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    doc_id   TEXT NOT NULL,
    chunk_no INTEGER NOT NULL,
    text     TEXT NOT NULL,
    vector   BLOB NOT NULL,
    PRIMARY KEY (doc_id, chunk_no)
);
CREATE TABLE IF NOT EXISTS usage (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id     TEXT NOT NULL,        -- in the real service this is the CLAIM from the
                                        -- auth lesson's verified token, never a client input
    model         TEXT NOT NULL,        -- small | large
    input_tokens  INTEGER NOT NULL,    -- from the response's usage field, always
    output_tokens INTEGER NOT NULL,
    mc_cost       REAL NOT NULL,        -- usage x MODELS rates, computed once, stored
    created_epoch REAL NOT NULL,
    created_date  TEXT NOT NULL         -- YYYY-MM-DD: the daily rollup key
);
CREATE TABLE IF NOT EXISTS budgets (
    tenant_id TEXT PRIMARY KEY,
    daily_mc  REAL NOT NULL
);
"""


def open_db(db_path) -> sqlite3.Connection:
    path = Path(db_path)
    if path.parent and str(path.parent):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


# ------------------------------------------------------- the stand-in retrieval
# (copied from apps/bg_ingestion_api.py so this app imports only offline_rag + stdlib;
# the ingestion lesson explains chunking, overlap and why headers are stripped)

_HEADER_RE = re.compile(r"\A---\n.*?\n---\n", re.S)


def strip_md_header(text: str) -> str:
    return _HEADER_RE.sub("", text, count=1)


def clean_text(text: str) -> str:
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()


def chunk_text(text: str, size: int = CHUNK_WORDS, overlap: int = OVERLAP_WORDS) -> list[str]:
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i:i + size]) for i in range(0, max(1, len(words)), step)]


def build_index(conn: sqlite3.Connection, embedder=None) -> int:
    """Embed the Meridian Markdown corpus (32 docs). Returns the number of chunks."""
    embedder = embedder or GloveAverageEmbedder()
    conn.execute("DELETE FROM chunks")
    for doc in load_docs():                      # the 32 Markdown documents (offline_rag)
        text = clean_text(strip_md_header(doc["text"]))
        for chunk_no, piece in enumerate(chunk_text(text)):
            blob = np.asarray(embedder.embed(piece), dtype=np.float32).tobytes()
            conn.execute("INSERT INTO chunks(doc_id, chunk_no, text, vector) VALUES(?,?,?,?)",
                         (doc["doc_id"], chunk_no, piece, blob))
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]


def retrieve(conn: sqlite3.Connection, embedder, query: str, k: int) -> list[tuple[str, int, str]]:
    """Top-k passages by cosine (unit vectors, so a dot product is the cosine)."""
    q = np.asarray(embedder.embed(query), dtype=np.float32)
    rows = conn.execute("SELECT doc_id, chunk_no, text, vector FROM chunks "
                        "ORDER BY doc_id, chunk_no").fetchall()
    scored = []
    for row in rows:
        v = np.frombuffer(row["vector"], dtype=np.float32)
        scored.append((float(v @ q), row["doc_id"], row["chunk_no"], row["text"]))
    scored.sort(reverse=True)
    return [(d, c, t) for _, d, c, t in scored[:k]]


# ---------------------------------------------------------------- ask + ledger

def build_prompt(conn: sqlite3.Connection, embedder, model: str, question: str) -> str:
    """The GroundedAssistant contract: Context: passages as [doc#chunk] lines, then Question:"""
    hits = retrieve(conn, embedder, question, MODELS[model]["context_passages"])
    context = "\n".join(f"[{doc}#{no}] {text}" for doc, no, text in hits)
    return f"Context:\n{context}\n\nQuestion: {question}"


def ask_model(conn: sqlite3.Connection, embedder, model: str, question: str) -> dict:
    """One model call: build prompt, call the stand-in, return (answer, usage, prompt)."""
    prompt = build_prompt(conn, embedder, model, question)
    assistant = GroundedAssistant(threshold=1)
    response = assistant.messages_create(messages=[{"role": "user", "content": prompt}])
    usage = response["usage"]                     # the Anthropic shape: input_tokens, output_tokens
    return {"answer": response["content"][0]["text"], "usage": usage, "prompt": prompt}


def mc_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """cost = in/1000 * rate_in + out/1000 * rate_out - the one line the whole ledger hangs on."""
    m = MODELS[model]
    return input_tokens / 1000 * m["rate_in"] + output_tokens / 1000 * m["rate_out"]


def record_usage(conn: sqlite3.Connection, *, tenant_id: str, model: str,
                 input_tokens: int, output_tokens: int, now: float) -> float:
    """Write one ledger row; returns the mc_cost that was recorded."""
    cost = mc_cost(model, input_tokens, output_tokens)
    day = time.strftime("%Y-%m-%d", time.gmtime(now))     # the daily rollup key
    conn.execute("INSERT INTO usage(tenant_id, model, input_tokens, output_tokens, mc_cost,"
                 " created_epoch, created_date) VALUES(?,?,?,?,?,?,?)",
                 (tenant_id, model, input_tokens, output_tokens, cost, now, day))
    conn.commit()
    return cost


def spend_today(conn: sqlite3.Connection, tenant_id: str, day: str) -> float:
    row = conn.execute("SELECT COALESCE(SUM(mc_cost), 0) FROM usage "
                       "WHERE tenant_id=? AND created_date=?", (tenant_id, day)).fetchone()
    return float(row[0])


def rollup(conn: sqlite3.Connection, day: str, tenant_id: str | None = None) -> list[dict]:
    """The daily rollup: one row per (tenant, model) - what a bill is made of."""
    sql = ("SELECT tenant_id, model, COUNT(*) calls, SUM(input_tokens) in_tok, "
           "SUM(output_tokens) out_tok, SUM(mc_cost) mc FROM usage WHERE created_date=? ")
    params: list = [day]
    if tenant_id is not None:
        sql += "AND tenant_id=? "
        params.append(tenant_id)
    sql += "GROUP BY tenant_id, model ORDER BY mc DESC"
    return [dict(r) for r in conn.execute(sql, params)]


def check_budget(conn: sqlite3.Connection, tenant_id: str, est_cost: float, now: float) -> None:
    """Raise BudgetExceeded if spend_today + est_cost would exceed the tenant's daily budget."""
    row = conn.execute("SELECT daily_mc FROM budgets WHERE tenant_id=?", (tenant_id,)).fetchone()
    if row is None:
        return                                      # no budget row = unlimited (a choice to make explicit)
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    spend = spend_today(conn, tenant_id, day)
    if spend + est_cost > row["daily_mc"]:
        seconds_left = max(1, 86400 - int(now % 86400))    # seconds until the daily window resets
        raise BudgetExceeded(seconds_left, spend, row["daily_mc"], est_cost)


# ---------------------------------------------------------------- router policies

def policies() -> dict[str, str]:
    """The three routing policies this app ships, in one honest line each."""
    return {
        "always-small": "every question to small: cheapest per call, wrong most often",
        "always-large": "every question to large: matches the best accuracy at ~5x the bill",
        "auto": "escalate: small first; if small refuses, retry the question with large "
                "(pays double only where the cheap model admits it cannot answer)",
    }


def run_policy(conn: sqlite3.Connection, embedder, policy: str, question: str,
               on_escalate: Callable | None = None) -> dict:
    """Run one question under one routing policy; the caller records the usage.

    `on_escalate` (optional) runs just BEFORE the escalation's large call, so a budget
    gate can refuse the expensive retry without ever making it."""
    if policy == "always-small":
        result = ask_model(conn, embedder, "small", question)
        return {"model": "small", "result": result}
    if policy == "always-large":
        result = ask_model(conn, embedder, "large", question)
        return {"model": "large", "result": result}
    if policy == "auto":                                # escalate on refusal
        small = ask_model(conn, embedder, "small", question)
        if not small["answer"].startswith(REFUSAL):
            return {"model": "small", "result": small}
        if on_escalate is not None:
            on_escalate()                       # may raise BudgetExceeded: the large call is never made
        big = ask_model(conn, embedder, "large", question)
        return {"model": "large", "result": big, "escalated": True,
                "first_usage": small["usage"]}
    raise ValueError(f"unknown policy {policy!r}; use one of {sorted(policies())}")


# ---------------------------------------------------------------- the API

class AskRequest(BaseModel):
    tenant_id: str
    question: str
    policy: str = "auto"           # always-small | always-large | auto


def create_app(db_path, *, now: float | None = None, budgets: dict[str, float] | None = None,
               embedder=None):
    """Build the FastAPI app. `now` is injectable (deterministic budgets in tests)."""
    embedder = embedder or GloveAverageEmbedder()
    now_fn = (lambda: time.time()) if now is None else (lambda: now)
    conn = open_db(db_path)
    n_chunks = build_index(conn, embedder)
    for tenant, daily_mc in (budgets or {}).items():
        conn.execute("INSERT OR REPLACE INTO budgets(tenant_id, daily_mc) VALUES(?,?)",
                     (tenant, daily_mc))
        conn.commit()

    app = FastAPI(title="cost_router_api", docs_url=None, redoc_url=None, openapi_url=None)

    def db() -> sqlite3.Connection:
        return conn

    @app.post("/ask")
    def ask(body: AskRequest):
        """One question under one policy. The budget is checked BEFORE the model is called:
        a request that would exceed today's budget gets 429 + Retry-After (seconds until
        the daily window resets), so the money is never spent and the client knows when
        to come back."""
        # the estimate must be for the policy's FIRST call: gating an always-large request
        # with the small estimate would let the expensive call straight through
        first_model = "large" if body.policy == "always-large" else "small"
        prompt_first = build_prompt(db(), embedder, first_model, body.question)
        est = estimate_tokens(prompt_first) + 40          # rough output allowance, explained in the lesson
        try:
            check_budget(db(), body.tenant_id, mc_cost(first_model, est, 40), now_fn())
        except BudgetExceeded as e:
            # the Retry-After header is the machine-readable half of the 429: a well-behaved
            # client reads it instead of guessing when to retry
            raise HTTPException(status_code=429, headers={"Retry-After": str(e.retry_after_s)},
                detail={
                "code": "over_budget", "message":
                f"today's spend is {e.spend:.3f} MC; this request would add ~{e.est_cost:.3f} MC "
                f"to a {e.budget:.3f} MC daily budget",
                "retry_after_s": e.retry_after_s}) from e

        def _gate_large():
            est_large = estimate_tokens(build_prompt(db(), embedder, "large", body.question)) + 40
            check_budget(db(), body.tenant_id, mc_cost("large", est_large, 40), now_fn())

        routed = run_policy(db(), embedder, body.policy, body.question, on_escalate=_gate_large)
        result = routed["result"]
        usage = result["usage"]
        cost = record_usage(db(), tenant_id=body.tenant_id, model=routed["model"],
                            input_tokens=usage["input_tokens"],
                            output_tokens=usage["output_tokens"], now=now_fn())
        if routed.get("escalated"):
            fu = routed["first_usage"]
            cost += record_usage(db(), tenant_id=body.tenant_id, model="small",
                                 input_tokens=fu["input_tokens"],
                                 output_tokens=fu["output_tokens"], now=now_fn())
        measured = usage["input_tokens"] + usage["output_tokens"]
        estimated = estimate_tokens(result["prompt"]) + stand_in_count_tokens(result["answer"])
        return {"policy": body.policy, "model_used": routed["model"],
                "escalated": bool(routed.get("escalated")),
                "answer": result["answer"],
                "usage": usage,
                "mc_cost": round(cost, 4),
                "estimate_check": {"estimated_tokens": estimated, "measured_tokens": measured,
                                   "note": "estimate from the GPT-2 tokenizer, measured from the "
                                           "response's usage field; they differ - see the lesson"}}

    @app.get("/usage/{day}")
    def usage_day(day: str, tenant_id: str | None = None):
        """The daily rollup: one row per (tenant, model). This is what a bill is made of."""
        return {"day": day, "rows": rollup(db(), day, tenant_id)}

    @app.get("/budgets")
    def budgets_view():
        now = now_fn()
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        rows = []
        for r in db().execute("SELECT * FROM budgets ORDER BY tenant_id"):
            rows.append({"tenant_id": r["tenant_id"], "daily_mc": r["daily_mc"],
                         "spent_today": round(spend_today(db(), r["tenant_id"], day), 4)})
        return {"day": day, "budgets": rows}

    @app.get("/models")
    def models_view():
        return {"currency": "MC per 1,000 tokens - INVENTED for this lesson, not a real price",
                "models": MODELS, "policies": policies()}

    return app


# ---------------------------------------------------------------- the run

def main():
    """Drive the service with FastAPI's TestClient; every number below is from a run."""
    from fastapi.testclient import TestClient

    work = Path(__file__).resolve().parent.parent / "data" / "cost_api"
    work.mkdir(parents=True, exist_ok=True)
    db_path = work / "costs.db"
    if db_path.exists():
        db_path.unlink()

    # a fixed teaching moment (18 Mar 2030, 04:00 UTC): budgets, windows and rollups are
    # deterministic because the clock is injected and the day is computed from it
    TEACH_NOW = 1900036800.0
    TEACH_DAY = time.strftime("%Y-%m-%d", time.gmtime(TEACH_NOW))
    budgets = {"acme": 2.0, "startup-co": 0.5}
    client = TestClient(create_app(db_path, now=TEACH_NOW, budgets=budgets))

    print("cost_router_api: token accounting, routing and a budget gate (offline stand-in)")
    print(f"(prices are INVENTED MC per 1,000 tokens: small {MODELS['small']['rate_in']}/"
          f"{MODELS['small']['rate_out']}, large {MODELS['large']['rate_in']}/{MODELS['large']['rate_out']};"
          " input/output)")
    print(f"(index: 32 Meridian Markdown documents; teaching day {TEACH_DAY}, all offline)\n")

    print("1. ONE QUESTION, TWO MODELS: the response's usage field is where cost comes from")
    q = "What is the refund request deadline?"
    for policy in ("always-small", "always-large"):
        r = client.post("/ask", json={"tenant_id": "acme", "question": q, "policy": policy}).json()
        u = r["usage"]
        print(f"   {r['model_used']:<5} usage={u}  -> {r['mc_cost']:.4f} MC   {r['answer'][:58]}")

    print("\n2. THE ROUTER: auto = small first, escalate to large when small refuses")
    q2 = "What is the absolute authenticated session duration?"   # small cannot ground this one
    r = client.post("/ask", json={"tenant_id": "acme", "question": q2, "policy": "auto"}).json()
    print(f"   '{q2}'")
    print(f"   escalated={r['escalated']} model_used={r['model_used']} mc_cost={r['mc_cost']}")
    print(f"   {r['answer'][:70]}")
    print("   (escalation only triggers on a REFUSAL - a confident wrong answer from small does")
    print("    not escalate; that blind spot is measured in the demo script and named in the lesson)")
    r = client.post("/ask", json={"tenant_id": "acme", "question": "What is the refund request deadline?",
                                  "policy": "auto"}).json()
    print(f"   easy question: escalated={r['escalated']} model_used={r['model_used']} "
          f"mc_cost={r['mc_cost']} (the cheap model answered, the expensive one stayed idle)")

    print("\n3. ESTIMATE VS MEASURED: the GPT-2 estimate bounds the spend; usage settles it")
    r = client.post("/ask", json={"tenant_id": "acme",
                                  "question": "Where do I find the invoice ID on a charge?",
                                  "policy": "always-small"}).json()
    print(f"   {r['estimate_check']}")
    print("   the ledger records the MEASURED numbers; the estimate only guards the budget gate")

    print("\n4. THE LEDGER AND THE DAILY ROLLUP: what a bill is made of")
    rows = client.get(f"/usage/{TEACH_DAY}", params={"tenant_id": "acme"}).json()["rows"]
    for row in rows:
        print(f"   tenant={row['tenant_id']:<8} model={row['model']:<5} calls={row['calls']} "
              f"in={row['in_tok']:>6} out={row['out_tok']:>4} mc={row['mc']:.4f}")
    total = sum(row["mc"] for row in rows)
    print(f"   acme's day so far: {total:.4f} MC of a 2.0 MC budget")

    print("\n5. THE BUDGET GATE: 429 with Retry-After, BEFORE the money is spent")
    # startup-co has a 0.5 MC budget: one large call (est ~1.1 MC) must be refused outright
    r = client.post("/ask", json={"tenant_id": "startup-co",
                                  "question": "What is the refund request deadline?",
                                  "policy": "always-large"})   # est ~0.8 MC > the 0.5 MC budget
    detail = r.json()["detail"]
    print(f"   startup-co, always-large -> {r.status_code} {detail['code']}")
    print(f"   Retry-After: {r.headers.get('retry-after')} s (seconds until the daily window resets)")
    print(f"   message: {detail['message']}")
    print("   the model was never called: the gate uses the ESTIMATE; a client that honours")
    print("   Retry-After comes back when the window resets instead of hammering the API")

    print("\n6. THE WHOLE PICTURE: /budgets after all of the above")
    for b in client.get("/budgets").json()["budgets"]:
        print(f"   {b['tenant_id']:<10} budget={b['daily_mc']} MC   spent_today={b['spent_today']} MC")

    print("\nno real prices, no real models, no network: MC is invented, the models are")
    print("scripted stand-ins, and the lesson's measured policy table comes from the demo script")


if __name__ == "__main__":
    main()
