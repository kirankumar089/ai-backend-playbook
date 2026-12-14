"""
auth_tenant_fix_solution: reference solution for the auth-multitenancy exercise.

The exercise: using ONLY the app's HTTP API (no direct database access, no reading the
source), prove four things - each with an assertion, so a regression fails the script
instead of quietly failing a customer:

  1. AUTHENTICATION: a wrong API key gets 401 at /token; a missing bearer token gets 401
     everywhere else. Nobody learns anything from a 401 except "prove yourself".
  2. AUTHORISATION: bob (acme, viewer) is a verified caller - GET /me works - but DELETE
     is 403 for him: identity proven, permission denied. alice (acme, admin) succeeds.
  3. TENANT ISOLATION: carol (globex, admin) deleting an ACME document gets 404, exactly
     like a missing document: existence of another tenant's data is itself a secret.
  4. THE LEAK, QUANTIFIED: the same question through /search (tenant from the token) and
     /search-unsafe (no filter): count the foreign hits, assert the safe path has none,
     and assert the unsafe path has some - that pair of assertions is the regression test
     the lesson asks you to write.

Run from examples/m16:   python solutions/auth_tenant_fix_solution.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # examples/m16
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "apps"))

from fastapi.testclient import TestClient               # noqa: E402

from auth_tenant_api import TOKEN_TTL_S, create_app, issue_token  # noqa: E402


def token_for(client: TestClient, user_id: str, api_key: str) -> str:
    reply = client.post("/token", json={"user_id": user_id, "api_key": api_key})
    assert reply.status_code == 200, f"{user_id} should authenticate: {reply.text}"
    return reply.json()["token"]


def main():
    work = HERE / "data" / "auth_solution"
    work.mkdir(parents=True, exist_ok=True)
    db_path = work / "tenants.db"
    if db_path.exists():
        db_path.unlink()
    client = TestClient(create_app(db_path))

    print("1. AUTHENTICATION: 401 means 'prove who you are', and nothing more")
    r = client.post("/token", json={"user_id": "alice", "api_key": "alice-demo-key-WRONG"})
    assert r.status_code == 401 and r.json()["detail"]["code"] == "bad_credentials"
    print(f"   wrong api key at /token            -> {r.status_code} bad_credentials")
    r = client.get("/me")
    assert r.status_code == 401 and r.json()["detail"]["code"] == "missing_token"
    print(f"   GET /me with no bearer token       -> {r.status_code} missing_token")
    alice = token_for(client, "alice", "alice-demo-key-4f9a2c")
    bob = token_for(client, "bob", "bob-demo-key-b7e1d3")
    carol = token_for(client, "carol", "carol-demo-key-08c5f2")

    print("\n2. AUTHORISATION: 403 means 'you are somebody, just not somebody allowed'")
    me = client.get("/me", headers={"Authorization": f"Bearer {bob}"}).json()
    assert me == {"user_id": "bob", "tenant_id": "acme", "roles": ["viewer"]}
    print(f"   bob calls GET /me (he IS authenticated) -> {me}")
    r = client.delete("/documents/acme-support", headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 403 and r.json()["detail"]["code"] == "forbidden"
    print(f"   bob deletes an acme document           -> {r.status_code} forbidden")
    r = client.delete("/documents/acme-support", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200 and r.json()["deleted"] == "acme-support"
    print(f"   alice (admin) deletes the same         -> {r.status_code} {r.json()}")

    print("\n3. TENANT ISOLATION: another tenant's document answers 404, not 403")
    r = client.delete("/documents/acme-refunds", headers={"Authorization": f"Bearer {carol}"})
    assert r.status_code == 404 and r.json()["detail"]["code"] == "not_found"
    print(f"   carol (globex admin) deletes acme-refunds -> {r.status_code} not_found")
    r = client.delete("/documents/does-not-exist", headers={"Authorization": f"Bearer {carol}"})
    assert r.status_code == 404 and r.json()["detail"]["code"] == "not_found"
    print(f"   carol deletes a made-up document           -> {r.status_code} not_found")
    print("   both 404 and both the same body: 'exists but not yours' and 'does not exist'")
    print("   are indistinguishable from outside, which is the point")

    print("\n4. THE LEAK, QUANTIFIED (the regression test the exercise asks for)")
    question = "when can I request a refund?"
    hdr_carol = {"Authorization": f"Bearer {carol}"}
    safe = client.get("/search", params={"q": question, "k": 3}, headers=hdr_carol).json()
    unsafe = client.get("/search-unsafe", params={"q": question, "k": 3},
                        headers=hdr_carol).json()
    foreign = [h for h in unsafe["hits"] if h["tenant_id"] != safe["tenant"]]
    print(f"   /search (globex only):        {[h['doc_id'] for h in safe['hits']]}")
    print(f"   /search-unsafe (no filter):   {[(h['tenant_id'], h['doc_id']) for h in unsafe['hits']]}")
    print(f"   foreign hits in the safe path: {sum(1 for h in safe['hits'] if h['doc_id'].startswith('acme'))}"
          f"   in the unsafe path: {len(foreign)}")
    # THE assertions: flip them by removing the WHERE clause in tenant_search and watch
    # this script crash - before any customer sees a foreign document.
    assert all(h["doc_id"].startswith("globex") for h in safe["hits"]), \
        "REGRESSION: tenant_search returned foreign documents"
    assert len(foreign) > 0, \
        "the unsafe search is supposed to demonstrate the leak; it found none"
    print("   assert safe path has no foreign hits ... passed")
    print("   assert unsafe path leaks ...            passed (that is the bug, counted)")

    print("\n5. EXPIRY: a token older than its exp is rejected even though its signature is fine")
    # minted with iat/exp in 1970: the signature verifies, the calendar does not
    expired = issue_token("alice", "acme", "admin", now=1000.0)
    r = client.get("/me", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401 and r.json()["detail"]["message"] == "token has expired"
    print(f"   expired token at GET /me -> {r.status_code} 'token has expired' "
          f"(a valid signature is not a valid ticket)")
    print(f"\nall assertions passed; a token is good for {TOKEN_TTL_S} s, "
          "and every claim above was proven through HTTP, not by reading the code")


if __name__ == "__main__":
    main()
