"""
errors_gameday: a game day for the Meridian service - break six things on purpose.

A game day is a scheduled rehearsal (the term comes from AWS/Netflix-style resilience
practice): the team injects a failure into a system that is currently HEALTHY, on
purpose, and checks that the service's answers are the ones the runbook promised -
BEFORE a real outage discovers the gaps for you.

This script injects the six ways the /ask pipeline actually fails, one at a time,
into the offline stand-in service (apps/errors_api.py) and prints the failure
matrix: what the client saw (status, error code, retryable, Retry-After), and what
the client should do next. It then checks the invariants that make the matrix
trustworthy - the ONE assertion that matters is written once and applied to all six:

    every failure answers with the same shape: code, message, request_id, retryable

because a client (or a retry loop) that has to know six shapes will get one wrong.

The six failures (all INJECTED as knobs - no real network, no real provider):
  1. slow model       the provider cannot finish inside the request's 10 s deadline
  2. provider 429     rate limited; the service passes the provider's Retry-After on
  3. provider 500     the upstream answered 500; not the client's fault, so retryable
  4. malformed JSON   the provider's payload could not be parsed
  5. truncated stream the stream ended before its stop event; half an answer is not
                      returned as if it were complete
  6. empty retrieval  the retrieval index is unreachable - and here the POLICY shows:
                      fail closed (503) or answer without context and say so (200,
                      degraded=true, the assistant's own refusal as the answer)

Run from examples/m16:   python errors_gameday.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "apps"))

import errors_api as E                      # noqa: E402
from fastapi.testclient import TestClient   # noqa: E402

TEACH_NOW = 1900036800.0                    # 18 Mar 2030, 04:00 UTC - fixed clock
WORK = HERE / "data" / "errors_gameday"
QUESTION = "What is the refund request deadline?"


def _n():
    """Fresh db path per scenario so no state leaks between failures."""
    WORK.mkdir(parents=True, exist_ok=True)
    p = WORK / f"gd{_n.i}.db"
    _n.i += 1
    if p.exists():
        p.unlink()
    return p


_n.i = 0


def stable_shape(r) -> dict | None:
    """THE assertion: an error response must carry the whole contract, or None if 200."""
    if r.status_code == 200:
        return None
    body = r.json()
    assert "error" in body, f"no error envelope: {body}"
    err = body["error"]
    for field in ("code", "message", "request_id", "retryable"):
        assert field in err, f"error body missing '{field}': {err}"
    assert err["request_id"] == r.headers.get("x-request-id"), "header/body request id mismatch"
    return err


def probe(label: str, knobs: dict, degrade: bool = False) -> dict:
    """Inject one failure, record what the client saw. One place, all six."""
    app = E.create_app(_n(), now=TEACH_NOW, knobs=knobs, degrade=degrade)
    client = TestClient(app)
    health_during = client.get("/health").status_code
    r = client.post("/ask", json={"question": QUESTION})
    err = stable_shape(r)
    body = r.json()
    ready = client.get("/ready")
    row = {
        "label": label,
        "status": r.status_code,
        "code": err["code"] if err else "(200 answered)",
        "retryable": err["retryable"] if err else "-",
        "retry_after": r.headers.get("retry-after", "-"),
        "request_id": r.headers.get("x-request-id"),
        "degraded": body.get("degraded"),
        "answer": body.get("answer", ""),
        "health": health_during,
        "ready_status": ready.json()["status"],
        "ready_failing": [c["name"] for c in ready.json()["checks"] if not c["ok"]],
        "detail": {k: v for k, v in (err or {}).items()
                   if k not in ("code", "message", "request_id", "retryable")},
    }
    return row


def main():
    print("errors_gameday: break six things on purpose, check the answers against the runbook")
    print("(service: apps/errors_api.py; failures injected as knobs; fixed clock; all offline)\n")

    print(f"baseline: a healthy service answers first - {QUESTION[:40]}")
    row = probe("baseline (healthy)", knobs={})
    assert row["status"] == 200 and row["degraded"] is False
    print(f"   200, degraded={row['degraded']}, answer: {row['answer'][:58]}...\n")

    print("the six failures, one at a time (each against a fresh, healthy service):")
    scenarios = [
        ("1 slow model (cannot fit 10 s)", {"model_slow": True}, False),
        ("2 provider 429", {"model_429": True}, False),
        ("3 provider 500", {"model_500": True}, False),
        ("4 malformed provider JSON", {"model_malformed": True}, False),
        ("5 truncated stream", {"model_truncated": True}, False),
        ("6a empty retrieval, fail closed", {"retrieval_down": True}, False),
        ("6b empty retrieval, degrade", {"retrieval_down": True}, True),
    ]
    rows = [probe(label, knobs, degrade) for label, knobs, degrade in scenarios]

    hdr = (f"   {'failure':<32} {'status':>6}  {'code':<22} {'retry':>5}  "
           f"{'Retry-After':>11}  request id / what the client does next")
    print(hdr)
    print("   " + "-" * (len(hdr) - 3))
    advice = {
        "deadline_exceeded": "retry with backoff; a smaller answer or model may fit",
        "rate_limited": "honour the Retry-After; then retry the SAME request",
        "upstream_error": "retry with backoff; page if the rate stays high",
        "upstream_malformed": "retry with backoff; alarm if it persists",
        "upstream_truncated": "retry with the SAME idempotency key; never show half text",
        "retrieval_unavailable": "fail loudly; do not answer without being asked to",
    }
    for r in rows:
        print(f"   {r['label']:<32} {r['status']:>6}  {r['code']:<22} "
              f"{str(r['retryable']):>5}  {r['retry_after']:>11}  "
              f"{r['request_id']}  {advice.get(r['code'], 'answer is marked degraded=true')}")

    print("\nthe invariants a game day exists to check:")
    # 1. the shape held for every failure (probe() asserted it; count the rows checked)
    n_checked = sum(1 for r in rows if r["status"] != 200)
    print(f"   1. one shape held: {n_checked} error responses, each with code, message,")
    print("      request_id, retryable - one client contract, not one per failure")
    # 2. the process never died: /health stayed 200 THROUGH every injected failure
    assert all(r["health"] == 200 for r in rows), "a failure took the process down"
    print("   2. /health stayed 200 through all of them - failures failed loudly,")
    print("      they did not crash the service (that is the whole point of the handlers)")
    # 3. readiness tracked the dependency that was actually broken
    assert rows[2]["ready_status"] == "not_ready" and rows[2]["ready_failing"] == ["model_responds"]
    print(f"   3. /ready tracked the real break: during the 500s it reported not_ready,")
    print(f"      failing={rows[2]['ready_failing']} - traffic drains from this pod, not all of them")
    # 4. the degraded row is honest: 200, but flagged, and the answer is a refusal
    dg = rows[-1]
    assert dg["status"] == 200 and dg["degraded"] is True
    assert dg["answer"].startswith("I could not find that in the provided documents.")
    print(f"   4. the degraded answer did NOT pretend: status 200 with degraded=true and")
    print(f"      the assistant's own refusal as the answer - no confident nonsense")
    # 5. the deadline row carries the arithmetic the client can check by hand
    dl = rows[0]
    assert dl["detail"]["stage"] == "model" and dl["detail"]["planned_s"] == 12.0
    assert abs(dl["detail"]["remaining_s"] - 9.6) < 1e-9     # 10.0 - 0.4 used by retrieval
    print(f"   5. the deadline row carries its arithmetic: stage={dl['detail']['stage']},")
    print("      planned=12.0 s vs 9.6 s remaining after retrieval's 0.4 s - checked by hand")

    print("\nthe recovery the matrix promises: a retry after a lost response is free")
    app = E.create_app(_n(), now=TEACH_NOW)
    client = TestClient(app)
    hdrs = {"Idempotency-Key": "gd-retry-1"}
    first = client.post("/ask", json={"question": QUESTION}, headers=hdrs).json()
    # the client never saw that response (network blip) and retries the SAME request
    retry = client.post("/ask", json={"question": QUESTION}, headers=hdrs).json()
    assert retry["replayed"] is True and retry["answer"] == first["answer"]
    assert retry["model_calls_total"] == first["model_calls_total"]
    print(f"   first attempt: 200, model_calls_total={first['model_calls_total']}")
    print(f"   retry (same key, same body): 200 replayed=true, "
          f"model_calls_total={retry['model_calls_total']} - the model was NOT billed twice")

    print("\nrunbook: what to do when the pages start arriving")
    print("   'answers are wrong'  -> grep the logs for event=degraded_answer (retrieval")
    print("      degraded?), event=ask_replayed (stale?), then check citation rate against")
    print("      the eval bar from the routing lesson - wrong-with-citations is a data")
    print("      problem, refusals are a retrieval problem, degraded=true is an outage")
    print("   'everything is slow'  -> grep code=deadline_exceeded (which stage in detail),")
    print("      the provider's latency, retrieval k; /ready stays 200 here because")
    print("      slowness is not unavailability - check the deadline_exceeded rate, not /ready")
    print("   'the bill spiked'    -> the routing lesson's ledger rollup by tenant and model;")
    print("      then look for retries without idempotency keys (model_calls_total vs")
    print("      request count) - a retry storm bills twice for every failure it hides")

    print("\nall assertions passed: the contract held under all six failures, /health never")
    print("died, /ready told the truth, degradation was labelled, and the retry was free")


if __name__ == "__main__":
    main()
