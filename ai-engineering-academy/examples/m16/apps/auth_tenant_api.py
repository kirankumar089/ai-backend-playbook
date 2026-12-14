"""
auth_tenant_api: a multi-tenant retrieval API with API keys, JWTs and per-tenant isolation.

What it teaches (Module 16, "Authentication, authorisation and multi-tenancy"):
  * AUTHENTICATION (who is calling): a user presents an API key; the server stores only its
    sha256 hash and checks guesses with hmac.compare_digest. A verified identity gets a
    short-lived JWT signed with HS256 and a pinned algorithm list.
  * AUTHORISATION (what that identity may do): roles travel inside the token; an endpoint
    demands the roles it needs. 401 = "you did not prove who you are"; 403 = "you proved who
    you are, and that is not enough".
  * MULTI-TENANCY (whose data may be touched): the tenant comes OUT OF THE VERIFIED TOKEN,
    never from a query parameter. Every query filters on it. /search-unsafe is the SAME
    search WITHOUT the filter: an antipattern route that exists only so the leak can be
    measured (a search for "refund deadline" returns the other tenant's policy too).

Storage: stdlib sqlite3. Vectors: GloVe stand-in embeddings (examples/offline_rag/embedders.py),
50 float32 numbers per chunk as a BLOB. Tokens: PyJWT (HS256, secret >= 32 bytes).
Everything is offline; the two tenants ("acme" and "globex") are invented.

What this is NOT: no identity provider, no refresh tokens, no token revocation, no HTTPS,
no rate limits, one SQLite file. See the lesson's "not production-ready" callout.

Public surface (what the Module 16 project can reuse):
  open_db, seed_demo_data, hash_key, verify_key, issue_token, decode_token, principal_of,
  tenant_search, naive_search, RedactingFilter, create_app, Principal, TOKEN_TTL_S, ALGORITHMS
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import re
import sqlite3
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # so offline_rag imports, run from anywhere

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel

import jwt

import numpy as np

from offline_rag.embedders import GloveAverageEmbedder

# ---------------------------------------------------------------- configuration

SECRET = b"academy-teaching-secret-key-32bytes!"   # 36 bytes: PyJWT 2.15.1 WARNS (but still works)
                                                    # if an HMAC key is shorter than 32 bytes.
TOKEN_TTL_S = 3600      # a token proves identity for one hour, then it must be re-issued.
ALGORITHMS = ["HS256"]  # the ONLY algorithm decode_token will accept. Pinning this list is the
                        # defence against "alg": "none" and algorithm-confusion attacks.

class TokenError(Exception):
    """Raised for anything that makes a bearer token unusable; the API answers 401."""


@dataclass(frozen=True)
class Principal:
    """The verified caller: who they are, which tenant's data is theirs, what they may do."""
    user_id: str
    tenant_id: str
    roles: tuple
    token: str = ""      # kept only so the log-redaction demo can prove it never leaks into logs


class TokenRequest(BaseModel):
    user_id: str
    api_key: str


# ---------------------------------------------------------------- storage

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id  TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    key_hash TEXT NOT NULL,          -- sha256 hex of the API key; the key itself is never stored
    roles    TEXT NOT NULL           -- comma-separated, e.g. 'admin,viewer'
);
CREATE TABLE IF NOT EXISTS chunks (
    tenant_id TEXT NOT NULL,
    doc_id   TEXT NOT NULL,
    chunk_no INTEGER NOT NULL,
    text     TEXT NOT NULL,
    vector   BLOB NOT NULL,          -- 50 float32 numbers = 200 bytes
    PRIMARY KEY (doc_id, chunk_no)
);
"""


def open_db(db_path) -> sqlite3.Connection:
    """Open the tenant database; one row-connection, exact keys (sqlite3.Row)."""
    path = Path(db_path)
    if path.parent and str(path.parent):
        path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: FastAPI runs sync endpoints in a worker thread pool, so the
    # connection must follow the request. Safe here because this teaching toy serves
    # requests sequentially; production would use a pool (a connection per request).
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


# ------------------------------------------------------- demo data (two tenants)

# The two tenants deliberately own documents with OVERLAPPING vocabulary, so a search
# without the tenant filter is visibly wrong: both answer "refund deadline" questions.
SEED_DOCS = {
    "acme": [
        ("acme-refunds", "Acme refund policy: refunds must be requested within 30 calendar "
                         "days of the original charge."),
        ("acme-support", "Acme support is available 9am to 5pm, Monday to Friday, by email only."),
    ],
    "globex": [
        ("globex-refunds", "Globex refund policy: refunds must be requested within 45 calendar "
                           "days and always need the invoice ID."),
        ("globex-support", "Globex support is available 24 hours a day, 7 days a week."),
    ],
}

SEED_USERS = [
    # user_id, tenant_id, api key (fixed demo values; a real system generates high-entropy
    # secrets and hands them to the user once), roles
    ("alice", "acme",   "alice-demo-key-4f9a2c", "admin,viewer"),
    ("bob",   "acme",   "bob-demo-key-b7e1d3",   "viewer"),
    ("carol", "globex", "carol-demo-key-08c5f2", "admin,viewer"),
]


def seed_demo_data(conn: sqlite3.Connection, embedder=None) -> None:
    """Populate users (hashed keys) and one chunk per demo document (embedded)."""
    embedder = embedder or GloveAverageEmbedder()
    for user_id, tenant_id, key, roles in SEED_USERS:
        conn.execute("INSERT OR REPLACE INTO users(user_id, tenant_id, key_hash, roles) "
                     "VALUES(?,?,?,?)", (user_id, tenant_id, hash_key(key), roles))
    for tenant_id, docs in SEED_DOCS.items():
        for doc_id, text in docs:
            conn.execute("INSERT OR REPLACE INTO chunks(tenant_id, doc_id, chunk_no, text, vector) "
                         "VALUES(?,?,?,?,?)", (tenant_id, doc_id, 0, text, embed_chunk(embedder, text)))
    conn.commit()


# ---------------------------------------------------------------- api keys

def hash_key(api_key: str) -> str:
    """The stored form of an API key: sha256 hex. Losing the DB loses hashes, not keys."""
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def verify_key(conn: sqlite3.Connection, user_id: str, api_key: str) -> sqlite3.Row | None:
    """Check an (user_id, api_key) pair in time-independent fashion.

    hmac.compare_digest's own documentation: "This function uses an approach designed to
    prevent timing analysis, making it appropriate for cryptography." A plain == would
    short-circuit: 'ak-al...' vs 'ak-bx...' stops at the first differing byte, and a
    stopwatch across many guesses turns that into one leaked character at a time.
    """
    row = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
    if row is None:
        # compare anyway, so a wrong user and a wrong key cost the same time as a wrong key
        hmac.compare_digest(hash_key(api_key), "0" * 64)
        return None
    if not hmac.compare_digest(row["key_hash"], hash_key(api_key)):
        return None
    return row


# ---------------------------------------------------------------- tokens

def issue_token(user_id: str, tenant_id: str, roles: str,
                *, secret: bytes = SECRET, now: float | None = None) -> str:
    """Mint a JWT. The claims that matter later: sub (who), tenant (whose data), roles (what)."""
    now = time.time() if now is None else now
    claims = {
        "sub": user_id,
        "tenant": tenant_id,
        "roles": roles.split(","),
        "iat": int(now),                       # issued-at: when this token was minted
        "exp": int(now) + TOKEN_TTL_S,         # expiry: after this, decode raises, no exceptions
    }
    return jwt.encode(claims, secret, algorithm="HS256")


def decode_token(token: str, *, secret: bytes = SECRET, algorithms=ALGORITHMS) -> dict:
    """Verify signature + expiry and return the claims.

    Raises TokenError for anything that makes the token unusable. PyJWT does the crypto;
    the important line is the algorithms= list - decoding WITHOUT it raises DecodeError
    ("It is required that you pass in a value for the 'algorithms' argument..."), i.e.
    PyJWT refuses to guess, and a token signed with any OTHER algorithm is rejected with
    InvalidAlgorithmError ("The specified alg value is not allowed").
    """
    try:
        return jwt.decode(token, secret, algorithms=list(algorithms))
    except jwt.ExpiredSignatureError as e:
        raise TokenError("token has expired") from e
    except jwt.InvalidAlgorithmError as e:
        raise TokenError("token algorithm is not allowed") from e
    except jwt.PyJWTError as e:
        # bad signature (InvalidSignatureError), malformed (DecodeError), alg=none with a
        # key (InvalidKeyError), ...: every one of them means "not a token I issued"
        raise TokenError(f"token rejected: {type(e).__name__}") from e


def principal_of(token: str, *, secret: bytes = SECRET) -> Principal:
    """Token -> Principal. The tenant comes from the VERIFIED claims and from nowhere else."""
    claims = decode_token(token, secret=secret)
    return Principal(user_id=claims["sub"], tenant_id=claims["tenant"],
                     roles=tuple(claims["roles"]), token=token)


# ---------------------------------------------------------------- tenant search

def embed_chunk(embedder, text: str) -> bytes:
    """Text -> 50 float32 numbers as a 200-byte BLOB (the same stand-in as m11/m16-bg)."""
    return np.asarray(embedder.embed(text), dtype=np.float32).tobytes()


def tenant_search(conn: sqlite3.Connection, embedder, query: str, tenant_id: str, k: int = 3):
    """The CORRECT search: WHERE tenant_id=? is applied BEFORE any scoring.

    This is a pre-filter: the other tenants' rows are never read, never scored, never
    ranked, so no cross-tenant score, text or document id can reach the response.
    """
    q = np.asarray(embedder.embed(query), dtype=np.float32)
    rows = conn.execute("SELECT doc_id, chunk_no, text, vector FROM chunks "
                        "WHERE tenant_id=? ORDER BY doc_id, chunk_no", (tenant_id,)).fetchall()
    scored = []
    for row in rows:
        v = np.frombuffer(row["vector"], dtype=np.float32)
        scored.append((float(v @ q), row["doc_id"], row["chunk_no"], row["text"]))
    scored.sort(reverse=True)
    return scored[:k]


def naive_search(conn: sqlite3.Connection, embedder, query: str, k: int = 3):
    """The ANTI-PATTERN: same search with NO tenant filter. Exists to be measured, not used.

    The lesson asks /search-unsafe to show exactly what this returns: the top hits include
    the OTHER tenant's policy, because lexical overlap ("refund policy ... calendar days")
    scores well regardless of who owns the text. Similarity has no concept of ownership;
    only the WHERE clause does.
    """
    q = np.asarray(embedder.embed(query), dtype=np.float32)
    rows = conn.execute("SELECT tenant_id, doc_id, chunk_no, text, vector FROM chunks "
                        "ORDER BY tenant_id, doc_id, chunk_no").fetchall()
    scored = []
    for row in rows:
        v = np.frombuffer(row["vector"], dtype=np.float32)
        scored.append((float(v @ q), row["tenant_id"], row["doc_id"], row["chunk_no"], row["text"]))
    scored.sort(reverse=True)
    return scored[:k]


# ---------------------------------------------------------------- log redaction

_AUTH_RE = re.compile(r"(?i)(authorization[\"'=:\s]+bearer\s+)[A-Za-z0-9._~+/=-]+")
_KEY_RE = re.compile(r"(?i)(api[_-]?key[\"'=:\s]+)[A-Za-z0-9._-]+")


class RedactingFilter(logging.Filter):
    """A logging.Filter that masks bearer tokens and API keys before they reach a sink.

    Why this belongs in AUTH code, not "later": a log that echoes request headers keeps a
    copy of every token the system ever issued, outliving their expiry, readable by anyone
    with log access (which is usually a much wider group than the API's users).
    """

    def __init__(self):
        super().__init__()
        # a library logger starts unconfigured: without an explicit level, .info() records
        # are dropped before this filter ever sees them
        LOGGER.setLevel(logging.INFO)

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        msg = _AUTH_RE.sub(r"\1***", msg)
        msg = _KEY_RE.sub(r"\1***", msg)
        record.msg, record.args = msg, None       # rewrite in place: no formatter re-expansion
        return True


LOGGER = logging.getLogger("authapi")


def log_line(level: int, message: str) -> str:
    """Emit one log line THROUGH the redacting filter and return the text that was written."""
    logger = LOGGER
    captured: list[str] = []

    class _Capture(logging.Handler):
        def emit(self, record):
            captured.append(self.format(record))

    handler = _Capture()
    logger.addHandler(handler)
    try:
        logger.log(level, message)
    finally:
        logger.removeHandler(handler)
    return captured[0] if captured else ""


# ---------------------------------------------------------------- the API

def require_role(role: str) -> Callable:
    """A FastAPI dependency factory: the principal must already be verified (401 handled
    upstream) and must hold `role`, otherwise the answer is 403 - identity proven,
    permission denied."""
    def _check(principal: "Principal" = Depends(None)) -> "Principal":
        if role not in principal.roles:
            raise HTTPException(status_code=403,
                                detail={"code": "forbidden",
                                        "message": f"role '{role}' is required for this endpoint"})
        return principal
    return _check


def create_app(db_path, *, secret: bytes = SECRET, embedder=None, now: float | None = None):
    """Build the FastAPI app. `now` is injectable so token times are deterministic in tests."""
    embedder = embedder or GloveAverageEmbedder()
    now_fn = (lambda: time.time()) if now is None else (lambda: now)
    conn = open_db(db_path)
    seed_demo_data(conn, embedder)

    app = FastAPI(title="auth_tenant_api", docs_url=None, redoc_url=None, openapi_url=None)
    conn_holder = {"conn": conn}
    LOGGER.addFilter(RedactingFilter())     # teaching log: every line through the mask

    def db() -> sqlite3.Connection:
        return conn_holder["conn"]

    def current_principal(request: Request) -> Principal:
        """THE dependency: Authorization: Bearer <jwt> -> verified Principal, or 401."""
        header = request.headers.get("authorization", "")
        if not header.lower().startswith("bearer "):
            raise HTTPException(status_code=401,
                                detail={"code": "missing_token",
                                        "message": "send 'Authorization: Bearer <token>'"})
        token = header.split(" ", 1)[1].strip()
        try:
            principal = principal_of(token, secret=secret)
        except TokenError as e:
            raise HTTPException(status_code=401,
                               detail={"code": "invalid_token", "message": str(e)}) from e
        LOGGER.info("user %s (tenant %s) authenticated", principal.user_id, principal.tenant_id)
        return principal

    @app.post("/token")
    def token(body: TokenRequest):
        """Exchange an API key for a short-lived JWT. Wrong user or key: 401."""
        LOGGER.info("token request for user %s api_key %s", body.user_id, body.api_key)
        row = verify_key(db(), body.user_id, body.api_key)
        if row is None:
            raise HTTPException(status_code=401,
                               detail={"code": "bad_credentials",
                                       "message": "user_id or api_key is wrong"})
        token_value = issue_token(row["user_id"], row["tenant_id"], row["roles"],
                                  secret=secret, now=now_fn())
        return {"token": token_value, "expires_in": TOKEN_TTL_S,
                "note": "the raw token is printed here only because this is a teaching toy"}

    @app.get("/me")
    def me(principal: Principal = Depends(current_principal)):
        """Who does the SERVER think is calling? Everything here came from the verified token."""
        return {"user_id": principal.user_id, "tenant_id": principal.tenant_id,
                "roles": list(principal.roles)}

    @app.get("/search")
    def search(q: str, k: int = 3, principal: Principal = Depends(current_principal)):
        """Tenant-filtered search: only the caller's own rows are ever scored."""
        hits = tenant_search(db(), embedder, q, principal.tenant_id, k)
        return {"tenant": principal.tenant_id, "hits": [
            {"doc_id": h[1], "chunk_no": h[2], "score": round(h[0], 3), "text": h[3]}
            for h in hits]}

    @app.get("/search-unsafe")
    def search_unsafe(q: str, k: int = 3, principal: Principal = Depends(current_principal)):
        """ANTI-PATTERN route (kept only to measure the leak): the same search WITHOUT the
        tenant filter. Note what it happily returns: the other tenants' documents."""
        hits = naive_search(db(), embedder, q, k)
        return {"requested_by_tenant": principal.tenant_id,
                "warning": "no tenant filter applied - this is the bug this lesson measures",
                "hits": [{"tenant_id": h[1], "doc_id": h[2], "score": round(h[0], 3), "text": h[4]}
                         for h in hits]}

    @app.delete("/documents/{doc_id}")
    def delete_document(doc_id: str, principal: Principal = Depends(current_principal)):
        """Right-to-delete, gated twice: admin role (403 for viewers) AND own tenant
        (another tenant's doc_id answers 404, exactly like a missing one - revealing
        'that document exists but belongs to someone else' is itself a leak)."""
        if "admin" not in principal.roles:
            raise HTTPException(status_code=403,
                               detail={"code": "forbidden",
                                       "message": "role 'admin' is required for this endpoint"})
        cur = db().execute("DELETE FROM chunks WHERE doc_id=? AND tenant_id=?",
                           (doc_id, principal.tenant_id))
        db().commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404,
                               detail={"code": "not_found",
                                       "message": "no such document in your tenant"})
        return {"deleted": doc_id, "chunks_removed": cur.rowcount}

    return app


# ---------------------------------------------------------------- the run

def main():
    """Drive the whole matrix with FastAPI's TestClient: every number below is from a run."""
    from fastapi.testclient import TestClient

    work = Path(__file__).resolve().parent.parent / "data" / "auth_api"
    work.mkdir(parents=True, exist_ok=True)
    db_path = work / "tenants.db"
    if db_path.exists():
        db_path.unlink()
    app = create_app(db_path)
    client = TestClient(app)          # no lifespan in this app, plain client is fine

    print("auth_tenant_api: two tenants, one index, and what the tenant filter is worth")
    print("(all tokens below are minted by this run; secrets are fixed teaching values)\n")

    print("1. AUTHENTICATION: exchange API keys for JWTs (wrong key -> 401)")
    for user, key in (("alice", "alice-demo-key-4f9a2c"), ("bob", "bob-demo-key-b7e1d3"),
                      ("carol", "carol-demo-key-08c5f2"), ("alice", "alice-demo-key-WRONG")):
        r = client.post("/token", json={"user_id": user, "api_key": key})
        line = f"   {user:<6} key ...{key[-6:]} -> {r.status_code}"
        if r.status_code == 200:
            line += f" (token: {len(r.json()['token'])} chars, expires in {r.json()['expires_in']} s)"
        else:
            line += f" ({r.json()['detail']['code']})"
        print(line)

    print("\n2. WHO IS CALLING: GET /me, straight from the verified token (no token -> 401)")
    alice_token = client.post("/token", json={"user_id": "alice",
                                             "api_key": "alice-demo-key-4f9a2c"}).json()["token"]
    print("   no Authorization header ->",
          client.get("/me").status_code, client.get("/me").json()["detail"]["code"])
    r = client.get("/me", headers={"Authorization": f"Bearer {alice_token}"})
    print("   alice's token ->", r.status_code, r.json())

    print("\n3. TENANT ISOLATION: carol (globex admin) asks the same question twice")
    carol_token = client.post("/token", json={"user_id": "carol",
                                              "api_key": "carol-demo-key-08c5f2"}).json()["token"]
    hdr = {"Authorization": f"Bearer {carol_token}"}
    safe = client.get("/search", params={"q": "when can I request a refund?", "k": 3}, headers=hdr).json()
    print("   /search (tenant from token):")
    for h in safe["hits"]:
        print(f"     {h['doc_id']:<16} score={h['score']}  {h['text'][:52]}...")
    unsafe = client.get("/search-unsafe", params={"q": "when can I request a refund?", "k": 3},
                        headers=hdr).json()
    print("   /search-unsafe (NO tenant filter):")
    for h in unsafe["hits"]:
        print(f"     {h['tenant_id']:<6} {h['doc_id']:<16} score={h['score']}  {h['text'][:52]}...")
    leaked = sum(1 for h in unsafe["hits"] if h["tenant_id"] != safe["tenant"])
    print(f"   the leak, counted: carol's top-{len(unsafe['hits'])} hits include {leaked} "
          f"acme document(s) she must never see (their 30-day refund policy)")

    print("\n4. AUTHORISATION: the 401 vs 403 vs 404 matrix on DELETE /documents/{doc_id}")
    bob_token = client.post("/token", json={"user_id": "bob",
                                            "api_key": "bob-demo-key-b7e1d3"}).json()["token"]
    print("   bob (acme, viewer) deletes acme-support   ->",
          client.delete("/documents/acme-support",
                       headers={"Authorization": f"Bearer {bob_token}"}).status_code,
          "(identity proven, role missing)")
    print("   carol (globex, admin) deletes acme-support ->",
          client.delete("/documents/acme-support",
                       headers={"Authorization": f"Bearer {carol_token}"}).status_code,
          "(exists, but not in her tenant - and that is all she learns)")
    r = client.delete("/documents/globex-support", headers=hdr)
    print("   carol (globex, admin) deletes globex-support ->", r.status_code, r.json())

    print("\n5. EXPIRY AND TAMPERING, through the same API")
    expired = issue_token("alice", "acme", "admin", secret=SECRET, now=1000.0)  # exp = 4600 (1970!)
    r = client.get("/me", headers={"Authorization": f"Bearer {expired}"})
    print("   expired token ->", r.status_code, f"({r.json()['detail']['message']})")
    h, p, s = alice_token.split(".")
    tampered = h + "." + p[:-2] + ("AA" if p[-2:] != "AA" else "BB") + "." + s
    r = client.get("/me", headers={"Authorization": f"Bearer {tampered}"})
    print("   tampered payload ->", r.status_code, f"({r.json()['detail']['message']})")

    print("\n6. LOG REDACTION: the token never reaches the log sink")
    line = log_line(logging.INFO, f"user alice authenticated; Authorization: Bearer {alice_token}")
    print("  ", line)
    print("   the raw token appears in the log line:", alice_token in line)
    print("   (the filter rewrote the message BEFORE any handler wrote it)")

    print("\nno network, no key server, no identity provider: PyJWT + sqlite3 + FastAPI, offline")


if __name__ == "__main__":
    main()
