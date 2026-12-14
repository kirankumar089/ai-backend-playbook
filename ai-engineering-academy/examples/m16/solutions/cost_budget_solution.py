"""
cost_budget_solution: reference solution for the routing-cost exercise.

The exercise: the CFO gives tenant "acme" a 15.0 MC daily budget and will not sign off
below 36/64 correct (56%) on the 64-question Meridian eval. Using ONLY the app's own
functions (cost_router_api) - no hardcoded counts, everything measured in this run:

  1. MEASURE the four policies (always-small, always-large, auto, naive words>12 router)
     for correctness and MC. Which is the CHEAPEST that still meets the bar?
  2. PROVE it under the budget gate: run the full eval for acme with a 15.0 MC budget,
     gating BOTH the first call and the escalation, and assert zero 429s - and that the
     ledger and the rollup agree to the token.
  3. BREAK it on purpose: same policy, budget cut to 5.0 MC. Catch BudgetExceeded, print
     the Retry-After, and prove the model was never called for a refused question (a
     refused question leaves NO ledger row).
  4. RECONCILE: ledger rows == answered questions + escalations; ledger total == rollup
     total - the two invariants that make the daily bill auditable.

Correctness is citation-level, as in the demo script: an answer is correct if it does not
refuse and cites a gold document (for the 8 unanswerable questions, only the refusal is
correct). Prices are INVENTED MC per 1,000 tokens; models are scripted stand-ins.

Run from examples/m16:   python solutions/cost_budget_solution.py
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # examples/m16
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "apps"))

import cost_router_api as C                             # noqa: E402
from offline_rag.grounded_chat import REFUSAL           # noqa: E402
from offline_rag.kb_loader import load_questions        # noqa: E402

TEACH_NOW = 1900036800.0          # 18 Mar 2030, 04:00 UTC - the fixed teaching moment
TEACH_DAY = time.strftime("%Y-%m-%d", time.gmtime(TEACH_NOW))
WORK = HERE / "data" / "cost_solution"
EMBEDDER = C.GloveAverageEmbedder()


def fresh_db(budget: float):
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / "budget.db"
    if path.exists():
        path.unlink()
    conn = C.open_db(path)
    C.build_index(conn, EMBEDDER)
    conn.execute("INSERT INTO budgets(tenant_id, daily_mc) VALUES('acme', ?)", (budget,))
    conn.commit()
    return conn


def is_correct(answer: str, gold_docs: list[str]) -> bool:
    refused = answer.strip().startswith(REFUSAL)
    if not gold_docs:
        return refused
    if refused:
        return False
    m = re.search(r"\[([^\]]+)\]", answer)
    return bool(m) and m.group(1).split("#")[0] in gold_docs


def measure(conn, qs) -> dict[str, tuple[int, float]]:
    """Correctness and MC for the four policies, straight from the app's functions."""
    out = {}
    for policy in ("always-small", "always-large", "auto"):
        n_ok = cost = 0.0
        for q in qs:
            r = C.run_policy(conn, EMBEDDER, policy, q["question"])
            u = r["result"]["usage"]
            cost += C.mc_cost(r["model"], u["input_tokens"], u["output_tokens"])
            if r.get("escalated"):
                fu = r["first_usage"]
                cost += C.mc_cost("small", fu["input_tokens"], fu["output_tokens"])
            n_ok += is_correct(r["result"]["answer"], q["gold_docs"])
        out[policy] = (int(n_ok), cost)
    n_ok = cost = 0.0
    for q in qs:                                    # the naive length router
        model = "large" if len(q["question"].split()) > 12 else "small"
        r = C.ask_model(conn, EMBEDDER, model, q["question"])
        cost += C.mc_cost(model, r["usage"]["input_tokens"], r["usage"]["output_tokens"])
        n_ok += is_correct(r["answer"], q["gold_docs"])
    out["naive(words>12)"] = (int(n_ok), cost)
    return out


def gated_run(conn, qs, tenant: str):
    """The full eval through the budget gate, escalation included. The auto policy is
    written out inline (small first; large only on refusal) so the escalation gate is
    explicit - and so a BLOCKED escalation still records the small call that did run."""
    n_ok = refused = escalations = blocked = rows = 0
    first_refusal = None
    for q in qs:
        # gate 1: refuse even the CHEAP call if today's spend could not absorb it
        try:
            prompt = C.build_prompt(conn, EMBEDDER, "small", q["question"])
            est = C.estimate_tokens(prompt) + 40
            C.check_budget(conn, tenant, C.mc_cost("small", est, 40), TEACH_NOW)
        except C.BudgetExceeded as e:
            refused += 1
            if first_refusal is None:
                first_refusal = e
            continue
        small = C.ask_model(conn, EMBEDDER, "small", q["question"])
        u = small["usage"]                             # the small call is ALWAYS billed,
        C.record_usage(conn, tenant_id=tenant, model="small",   # escalation or not
                       input_tokens=u["input_tokens"],
                       output_tokens=u["output_tokens"], now=TEACH_NOW)
        rows += 1
        if not small["answer"].startswith(REFUSAL):
            n_ok += is_correct(small["answer"], q["gold_docs"])
            continue
        # small refused: the escalation is the expensive part, so gate it BEFORE the call
        try:
            est_l = C.estimate_tokens(C.build_prompt(conn, EMBEDDER, "large", q["question"])) + 40
            C.check_budget(conn, tenant, C.mc_cost("large", est_l, 40), TEACH_NOW)
        except C.BudgetExceeded as e:
            blocked += 1
            if first_refusal is None:
                first_refusal = e
            n_ok += is_correct(small["answer"], q["gold_docs"])
            continue
        big = C.ask_model(conn, EMBEDDER, "large", q["question"])
        u = big["usage"]
        C.record_usage(conn, tenant_id=tenant, model="large",
                       input_tokens=u["input_tokens"], output_tokens=u["output_tokens"],
                       now=TEACH_NOW)
        rows += 1
        escalations += 1
        n_ok += is_correct(big["answer"], q["gold_docs"])
    return {"correct": n_ok, "escalations": escalations, "blocked": blocked,
            "refused": refused, "rows": rows, "first_refusal": first_refusal}


def main():
    print("cost_budget_solution: pick the cheapest policy that meets the bar, prove it")
    print("under the budget gate, then break it on purpose (day 2030-03-18, fixed clock)\n")
    qs = load_questions()

    print("1. MEASURE the four policies (citation-level correctness, invented MC prices)")
    conn = fresh_db(0.0)                            # budget 0 = no gate rows; measurement only
    conn.execute("DELETE FROM budgets"); conn.commit()
    scores = measure(conn, qs)
    conn.close()
    for policy, (n_ok, cost) in scores.items():
        print(f"   {policy:<16} correct {n_ok:>2}/64   MC {cost:>6.2f}")
    BAR = 36
    feasible = {p: c for p, (n_ok, c) in scores.items() if n_ok >= BAR}
    pick = min(feasible, key=lambda p: feasible[p])
    assert pick == "auto", f"expected auto to be the cheapest feasible policy, got {pick}"
    print(f"   the bar is {BAR}/64; feasible: {sorted(feasible)} -> cheapest is '{pick}' "
          f"at {feasible[pick]:.2f} MC")
    print("   always-small is cheapest per call but scores "
          f"{scores['always-small'][0]} - below the bar, so cheapness is irrelevant")

    print("\n2. PROVE auto under the 15.0 MC budget gate: full eval, zero 429s")
    conn = fresh_db(15.0)
    run = gated_run(conn, qs, "acme")
    assert run["refused"] == 0, f"expected no first-call 429s, got {run['refused']}"
    assert run["blocked"] == 0, f"expected no blocked escalations, got {run['blocked']}"
    print(f"   answered 64/64, escalations {run['escalations']}, correct {run['correct']}, "
          f"429s {run['refused']}, blocked escalations {run['blocked']}")
    rows = C.rollup(conn, TEACH_DAY, "acme")
    for row in rows:
        print(f"   rollup: model={row['model']:<5} calls={row['calls']:>3}  "
              f"in={row['in_tok']:>6} out={row['out_tok']:>4}  mc={row['mc']:.3f}")
    spend = C.spend_today(conn, "acme", TEACH_DAY)
    assert spend < 15.0, f"spend {spend} should fit under the 15.0 MC budget"
    print(f"   spend_today: {spend:.3f} MC of 15.0 MC - the gate never had to fire")

    print("\n3. BREAK it on purpose: same policy, budget cut to 5.0 MC")
    conn.close()
    conn = fresh_db(5.0)
    run5 = gated_run(conn, qs, "acme")
    assert run5["refused"] > 0, "a 5.0 MC budget should gate the first calls mid-eval"
    assert run5["blocked"] > 0, "a 5.0 MC budget should also block escalations mid-eval"
    e = run5["first_refusal"]
    assert e.retry_after_s == 72000                  # 04:00 UTC -> 20 h to the window reset
    print(f"   first-call 429s: {run5['refused']}, blocked escalations: {run5['blocked']}")
    print(f"   first refusal: {e}")
    print(f"   Retry-After: {e.retry_after_s} s (seconds until the daily window resets)")
    spend5 = C.spend_today(conn, "acme", TEACH_DAY)
    assert spend5 <= 5.0, f"the gate must cap spend at the budget: {spend5}"
    print(f"   spend stopped at {spend5:.3f} MC of 5.00 MC: a refused question leaves")
    print("   NO ledger row for its first call - the money was never spent, that is the")
    print("   gate's job; a BLOCKED escalation still bills the small call that did run")

    print("\n4. RECONCILE: the two invariants that make the bill auditable")
    n_rows, ledger_total = conn.execute(
        "SELECT COUNT(*), SUM(mc_cost) FROM usage").fetchone()
    rollup_total = sum(r["mc"] for r in C.rollup(conn, TEACH_DAY, "acme"))
    answered = 64 - run5["refused"]
    assert n_rows == answered + run5["escalations"], \
        f"rows {n_rows} != answered {answered} + escalations {run5['escalations']}"
    assert abs(ledger_total - rollup_total) < 1e-9, "ledger and rollup disagree"
    print(f"   ledger rows {n_rows} == answered {answered} + escalations {run5['escalations']}")
    print(f"   ledger total {ledger_total:.3f} MC == rollup total {rollup_total:.3f} MC")
    conn.close()
    print("\nall assertions passed: the policy choice is a measured decision, the budget")
    print("gate is proven both ways (fits, then fires), and the ledger reconciles")


if __name__ == "__main__":
    main()
