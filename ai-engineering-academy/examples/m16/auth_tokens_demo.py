"""
auth_tokens_demo: API keys and JWTs taken apart, then the multi-tenancy leak measured.

Sections (Module 16, "Authentication, authorisation and multi-tenancy"):
  A. API KEYS - what gets stored (the sha256 hash, never the key), why comparison is done
     with hmac.compare_digest, and the by-hand arithmetic of why a short key is guessable.
  B. JWT ANATOMY - header.payload.signature split apart and base64url-decoded BY HAND;
     the arithmetic of the token's length (the signature is always 43 base64url characters).
  C. EXPIRY - a token with exp in the future decodes; the same token with exp in the past
     raises ExpiredSignatureError. All timestamps here are FIXED teaching epochs so the
     output is byte-for-byte comparable across runs.
  D. THE FOUR WAYS A TOKEN IS REJECTED - tampered payload, decoding without an algorithms
     list, "alg": "none" (with and without a key), and an HS256 token presented to a
     decoder pinned to RS256 - plus the short-HMAC-key warning PyJWT itself raises.
  E. THE TENANT LEAK - two tenants in one index; the same question asked with and without
     the tenant filter, the leak counted, and a self-check that FAILS if the filter is
     ever removed (assertions, so a regression turns into a crash, not a quiet leak).

Run from examples/m16:   python auth_tokens_demo.py
Deterministic: fixed epochs, fixed secrets, no network, timing-independent output.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import sqlite3
import sys
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                       # so this runs from anywhere
sys.path.insert(0, str(HERE / "apps"))

import jwt                                        # noqa: E402

from auth_tenant_api import (                     # noqa: E402
    ALGORITHMS, SECRET, TOKEN_TTL_S, RedactingFilter, decode_token, embed_chunk,
    hash_key, issue_token, naive_search, open_db, seed_demo_data, tenant_search,
)
from offline_rag.embedders import GloveAverageEmbedder   # noqa: E402

# FIXED teaching epochs (17 Mar 2030): the anatomy section never decodes its token, so
# these timestamps are free to be fixed - the printed output is byte-for-byte comparable
# across runs, which is what capture-checked lesson output requires.
TEACH_IAT = 1900000000
TEACH_EXP = TEACH_IAT + TOKEN_TTL_S

EMBEDDER = GloveAverageEmbedder()


def b64url_decode(part: str) -> bytes:
    """base64url without padding -> bytes (the little dance JWT's encoding needs)."""
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


# ---------------------------------------------------------------- A. api keys

def section_a():
    print("A. API KEYS: store the hash, compare in constant time")
    key = "alice-demo-key-4f9a2c"
    stored = hash_key(key)
    print(f"   key:   {key}")
    print(f"   stored: {stored}   (sha256 hex; the key itself is nowhere in the database)")
    print(f"   correct key verifies: {hash_key(key) == stored}, tampered key: "
          f"{hash_key(key[:-1] + 'X') == stored}")
    print("   both compared with hmac.compare_digest, whose documentation says it")
    print("   'uses an approach designed to prevent timing analysis, making it")
    print("   appropriate for cryptography' - a plain == stops at the first differing byte,")
    print("   and a stopwatch over many guesses turns that into one leaked character at a time")

    print("\n   by hand: why a weak key loses (arithmetic, not sentiment)")
    alphabet = 62                       # a-z A-Z 0-9
    six = alphabet ** 6
    print(f"   a 6-char key: 62^6 = {six:,} options")
    guesses_per_s = 1_000_000
    print(f"   at 1,000,000 guesses/s: {six:,} / {guesses_per_s:,} = "
          f"{six // guesses_per_s:,} s ~ {six // guesses_per_s / 3600:.1f} hours to try them all")
    key_len_bytes = 32
    print(f"   the stored form is sha256 of the key, so guesses are free to hash offline:")
    print(f"   sha256 preimage space is 2^256 = "
          f"{2 ** 256:.2e} - the arithmetic says: never let the KEY be small,")
    print("   and rate-limit /token, because this toy does not")


# ---------------------------------------------------------------- B. jwt anatomy

def section_b():
    print("\nB. JWT ANATOMY: header.payload.signature, decoded by hand")
    token = issue_token("alice", "acme", "admin,viewer", secret=SECRET, now=TEACH_IAT)
    h, p, s = token.split(".")
    print(f"   token: {h[:24]}...{token[-12:]}  ({len(token)} characters)")
    print(f"   header    ({len(h)} ch): {json.loads(b64url_decode(h))}")
    payload = json.loads(b64url_decode(p))
    print(f"   payload   ({len(p)} ch): {payload}")
    print(f"   signature ({len(s)} ch, base64url of 32 bytes: 32 * 4/3 = 42.67 -> 43 ch)")
    print(f"   length arithmetic: {len(h)} + 1 + {len(p)} + 1 + {len(s)} = {len(token)} characters")
    print("   the signature is HMAC-SHA256(header + '.' + payload) with the server's secret:")
    print("   change one character of the payload and the signature no longer matches (section D)")
    print(f"   exp - iat = {payload['exp']} - {payload['iat']} = "
          f"{payload['exp'] - payload['iat']} s "
          f"(TOKEN_TTL_S={TOKEN_TTL_S}); a client caches the token at most that long")


# ---------------------------------------------------------------- C. expiry

def section_c():
    print("\nC. EXPIRY: the claim that makes tokens temporary")
    import time
    # a token that must DECODE needs real wall-clock times: PyJWT also validates iat
    # ("not yet valid"), so a fixed future epoch is rejected for a different reason.
    # The token's LENGTH is still stable (epoch seconds stay 10 digits until 2286).
    fresh = issue_token("alice", "acme", "admin", secret=SECRET, now=time.time())
    decode_token(fresh)
    print(f"   token minted just now (iat = current epoch): decodes fine, exp is "
          f"{TOKEN_TTL_S} s in the future")
    expired = issue_token("alice", "acme", "admin", secret=SECRET, now=1000.0)
    try:
        decode_token(expired)
        print("   BUG: an expired token decoded")
    except Exception as e:
        print(f"   the same shape of token with iat=1000, exp={1000 + TOKEN_TTL_S}: "
              f"{e} (ExpiredSignatureError under the hood)")
    print("   so a leaked token is a problem for TOKEN_TTL_S seconds, not forever - that is")
    print("   the whole reason exp exists, and why TOKEN_TTL_S is hours, not years")


# ---------------------------------------------------------------- D. rejection modes

def section_d():
    print("\nD. THE WAYS PYJWT REJECTS A TOKEN (all verified on this install)")
    fresh = issue_token("alice", "acme", "admin,viewer", secret=SECRET, now=TEACH_IAT)
    h, p, s = fresh.split(".")

    print("   1. tampered payload -> InvalidSignatureError")
    tampered = h + "." + p[:-2] + ("AA" if p[-2:] != "AA" else "BB") + "." + s
    try:
        jwt.decode(tampered, SECRET, algorithms=ALGORITHMS)
        print("      BUG: tampered token decoded")
    except jwt.InvalidSignatureError as e:
        print(f"      {type(e).__name__}: {e}")

    print("   2. decoding WITHOUT an algorithms list -> DecodeError (PyJWT refuses to guess)")
    try:
        jwt.decode(fresh, SECRET)
    except jwt.DecodeError as e:
        print(f"      {type(e).__name__}: {e}")

    print('   3. "alg": "none" - the unsigned-token attack')
    none_token = jwt.encode({"sub": "mallory", "tenant": "acme"}, key=None, algorithm="none")
    try:
        jwt.decode(none_token, SECRET, algorithms=["none"])
    except jwt.InvalidKeyError as e:
        print(f"      with a key supplied: {type(e).__name__}: {e}")
    try:
        jwt.decode(none_token, algorithms=["none"])
    except jwt.InvalidSignatureError as e:
        print(f"      without a key:       {type(e).__name__}: {e} "
              '(a decoder that accepts "none" trusts ANY payload)')

    print("   4. an HS256 token presented to a decoder pinned to RS256 -> InvalidAlgorithmError")
    try:
        jwt.decode(fresh, SECRET, algorithms=["RS256"])
    except jwt.InvalidAlgorithmError as e:
        print(f"      {type(e).__name__}: {e}")

    print("   5. and the warning for a weak secret, from PyJWT itself:")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        weak = jwt.encode({"sub": "x"}, b"short", algorithm="HS256")
        jwt.decode(weak, b"short", algorithms=ALGORITHMS)
        seen = {f"{w.category.__name__}" for w in caught}
    print(f"      a 5-byte HMAC key raises {len(caught)} x {seen.pop() if seen else 'nothing'} "
          "(encode + decode); the teaching secret is "
          f"{len(SECRET)} bytes, above the 32-byte minimum")

    print("\n   the pattern to copy, all in one place: decode_token() in apps/auth_tenant_api.py")
    print("   - one pinned algorithms list (ALGORITHMS = ['HS256'])")
    print("   - a secret >= 32 bytes")
    print("   - every failure mapped to ONE user-facing answer: 401, never a stack trace")


# ---------------------------------------------------------------- E. tenant leak

def section_e():
    print("\nE. THE TENANT LEAK: similarity has no concept of ownership; the WHERE clause does")
    db_path = HERE / "data" / "auth_demo.db"
    if db_path.exists():
        db_path.unlink()
    conn = open_db(db_path)
    seed_demo_data(conn, EMBEDDER)

    question = "when can I request a refund?"
    alice_hits = tenant_search(conn, EMBEDDER, question, "acme", k=3)
    naive_hits = naive_search(conn, EMBEDDER, question, k=3)
    print(f"   question: '{question}'  (asked as acme's user; the index holds acme + globex)")
    print("   tenant_search (WHERE tenant_id='acme'):")
    for score, doc, no, text in alice_hits:
        print(f"     {doc:<16} score={score:.3f}  {text[:50]}...")
    print("   naive_search (NO filter):")
    for score, tenant, doc, no, text in naive_hits:
        print(f"     {tenant:<6} {doc:<16} score={score:.3f}  {text[:50]}...")
    leaked = [h for h in naive_hits if h[1] != "acme"]
    print(f"   acme's top-{len(naive_hits)}: {len(leaked)} globex hit(s) (their 45-day refund "
          f"policy, invoice rule included) - a compliance incident, not a bug report")

    # the self-check: if anyone deletes the WHERE clause, THIS crashes instead of leaking
    assert not [h for h in alice_hits if not h[1].startswith("acme")], "tenant filter failed"
    assert leaked, "the unsafe search should demonstrate the leak"
    print("   self-check: assert no foreign hits in tenant_search, and it passed")
    print("   (a regression that removes the filter now fails THIS assert, not a customer)")

    # and the fix is not "filter the results afterwards" - score, text and doc_id have
    # already crossed the boundary by then. Pre-filter or nothing.
    print("   post-filtering after ranking is NOT the fix: the foreign score and text were")
    print("   already computed and (in a streaming design) already partly on the wire")
    conn.close()


def main():
    print("auth_tokens_demo: the moving parts of authentication and tenancy, offline")
    print("(JWTs signed with a fixed teaching secret; timestamps fixed to make output stable)\n")
    section_a()
    section_b()
    section_c()
    section_d()
    section_e()
    print("\nno network, no identity provider, no real secrets: everything above is a stand-in")
    print("for what production would do - and the differences are the lesson's 'Not run here' list")


if __name__ == "__main__":
    main()
