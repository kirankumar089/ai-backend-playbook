"""
errors_contract_solution: reference solution for the production-errors exercise.

The exercise: "a contract is only real if a test can be written against it." The
service (apps/errors_api.py) promises five things; prove each one over HTTP (the
TestClient speaks the same HTTP a client would), with assertions, not opinions:

  1. ONE SHAPE. Write ONE assertion function and walk ALL SIX injected failures
     through it: every error body carries code, message, request_id, retryable,
     and the body's request_id equals the X-Request-Id header.
  2. HEALTH vs READINESS. While the provider 500s, /ready must say not_ready with
     the named check failing while /health stays 200 - and after the provider
     recovers, /ready must say ready again.
  3. IDEMPOTENCY. A retry storm (1 first attempt + 3 retries) without keys bills
     4 model calls; with one Idempotency-Key it bills 1. Predict both numbers
     by hand BEFORE measuring, then assert the measurements.
  4. REDACTION. Inject a secret through the public logging surface and assert it
     never reaches a captured log line - and that the masking left valid JSON.
  5. DEADLINE ARITHMETIC. Before sending anything, predict the 504's fields by
     hand (stage, planned_s, remaining_s) from the stage budgets; then assert
     the actual response matches the prediction.

Run from examples/m16:   python solutions/errors_contract_solution.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # examples/m16
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "apps"))

import errors_api as E                                 # noqa: E402
from fastapi.testclient import TestClient              # noqa: E402

TEACH_NOW = 1900036800.0          # 18 Mar 2030, 04:00 UTC - the fixed teaching moment
WORK = HERE / "data" / "errors_solution"
QUESTION = "What is the refund request deadline?"
_n = 0


def fresh(knobs: dict | None = None, degrade: bool = False):
    """A fresh app+client per scenario, so no state leaks between proofs."""
    global _n
    _n += 1
    WORK.mkdir(parents=True, exist_ok=True)
    db = WORK / f"solution{_n}.db"
    if db.exists():
        db.unlink()
    return TestClient(E.create_app(db, now=TEACH_NOW, knobs=knobs, degrade=degrade))


def assert_shape(r):
    """Proof 1's single assertion: the whole contract, checked on any error response."""
    assert r.status_code != 200, "expected a failure, got a 200"
    err = r.json()["error"]
    for field in ("code", "message", "request_id", "retryable"):
        assert field in err, f"missing '{field}' in {err}"
    assert err["request_id"] == r.headers.get("x-request-id"), "request id mismatch"
    return err


def main():
    print("errors_contract_solution: prove the contract with tests, not opinions")
    print("(service: apps/errors_api.py over HTTP; fixed clock 2030-03-18; all offline)\n")

    print("1. ONE SHAPE: a single assertion function walked through all six failures")
    knobs = {
        "slow model (12 s planned)": {"model_slow": True},
        "provider 429": {"model_429": True},
        "provider 500": {"model_500": True},
        "malformed provider JSON": {"model_malformed": True},
        "truncated stream": {"model_truncated": True},
        "empty retrieval (fail closed)": {"retrieval_down": True},
    }
    for label, kw in knobs.items():
        r = fresh(kw).post("/ask", json={"question": QUESTION})
        err = assert_shape(r)
        print(f"   {label:<30} -> {r.status_code} {err['code']:<22} retryable={err['retryable']}")
    print("   one function, six failures, one client contract - the assertion never")
    print("   asked WHICH failure it was looking at")

    print("\n2. HEALTH vs READINESS during a provider outage, and after recovery")
    client = fresh({"model_500": True})
    h, rd = client.get("/health"), client.get("/ready")
    failing = [c["name"] for c in rd.json()["checks"] if not c["ok"]]
    assert h.status_code == 200 and rd.status_code == 503
    assert failing == ["model_responds"]
    print(f"   provider erroring: /health {h.status_code} (liveness - do not restart")
    print(f"   the pod), /ready 503 with failing={failing} (drain this pod)")
    recovered = fresh()                                   # provider back: no knob
    rd2 = recovered.get("/ready")
    assert rd2.status_code == 200 and rd2.json()["status"] == "ready"
    print(f"   provider recovered: /ready {rd2.status_code} ready - traffic returns; nothing")
    print("   was restarted: readiness routed around the outage, liveness kept the pod alive")

    print("\n3. IDEMPOTENCY: predict the billing by hand, then measure")
    print("   prediction: 1 attempt + 3 retries WITHOUT a key = 4 model calls (every")
    print("   retry re-runs the model); WITH one Idempotency-Key = 1 model call (3 of")
    print("   the 4 requests replay the stored response)")
    client = fresh()
    for _ in range(4):                                     # the storm, no keys
        no_key = client.post("/ask", json={"question": QUESTION}).json()
    assert no_key["model_calls_total"] == 4, "without keys every retry bills"
    print(f"   measured: 4 identical requests, no keys -> model_calls_total="
          f"{no_key['model_calls_total']} (4x the bill, 0x the extra value)")
    client = fresh()
    hdrs = {"Idempotency-Key": "storm-1"}
    with_key = None
    for _ in range(4):                                     # the storm, one key
        with_key = client.post("/ask", json={"question": QUESTION}, headers=hdrs).json()
    assert with_key["model_calls_total"] == 1 and with_key["replayed"] is True
    print(f"   measured: 4 identical requests, one key -> model_calls_total="
          f"{with_key['model_calls_total']} replayed={with_key['replayed']} (billed once)")
    conflict = client.post("/ask", json={"question": "a different question"}, headers=hdrs)
    err = assert_shape(conflict)
    assert conflict.status_code == 409 and err["retryable"] is False
    print(f"   same key, new work -> {conflict.status_code} {err['code']} retryable="
          f"{err['retryable']} (the key identifies a request, not a customer)")

    print("\n4. REDACTION: a secret goes in, nothing readable comes out")
    n_before = len(E.LOGS)
    E.json_log("info", "probe", "req-9999", TEACH_NOW,
               authorization="Bearer sk-live-secret-xyz", note="masking proof")
    leaked = [ln for ln in E.LOGS[n_before:] if "sk-live-secret-xyz" in ln]
    assert not leaked, "the secret reached a log sink"
    masked = E.LOGS[-1]
    assert json.loads(masked)["authorization"] == "Bearer ***"
    print(f"   logged: {masked}")
    print("   the filter rewrote the record BEFORE any sink saw it, and the line is")
    print("   still valid JSON - masking that corrupts the line loses the log entry too")

    print("\n5. DEADLINE ARITHMETIC: predict the 504's fields by hand, then check")
    total = E.TOTAL_DEADLINE_S
    retrieval, model = E.RETRIEVAL_PLANNED_S, E.SLOW_MODEL_PLANNED_S
    predicted_remaining = round(total - retrieval, 1)      # 10.0 - 0.4 = 9.6, by hand
    print(f"   by hand: retrieval takes {retrieval} s of the {total} s budget, leaving "
          f"{predicted_remaining} s; the model plans {model} s; {model} > {predicted_remaining}")
    print(f"   so the model stage must refuse with planned_s={model}, "
          f"remaining_s={predicted_remaining} - before calling the provider")
    r = fresh({"model_slow": True}).post("/ask", json={"question": QUESTION})
    err = assert_shape(r)
    assert r.status_code == 504 and err["code"] == "deadline_exceeded"
    assert err["stage"] == "model" and err["planned_s"] == model
    assert abs(err["remaining_s"] - predicted_remaining) < 1e-9
    print(f"   measured: 504 stage={err['stage']} planned_s={err['planned_s']} "
          f"remaining_s={err['remaining_s']} - prediction matched to the decimal")
    print("   (the provider was never called: refusing work you cannot finish is the")
    print("   cheaper failure - no tokens, no latency, retryable=true)")

    print("\nall five proofs passed: the contract is testable, and therefore real")


if __name__ == "__main__":
    main()
