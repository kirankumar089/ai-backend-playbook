"""
cost_router_demo: the bill, measured - estimate vs actual, four routing policies, and the
budget gate, all on the 64-question Meridian eval set.

Sections (Module 16, "Model routing, token tracking and cost management"):
  A. ESTIMATE VS MEASURED - a real GPT-2 BPE tokenizer counts prompts before the call; the
     stand-in's usage field counts them after. The two disagree, and that is normal: the
     estimate guards the budget, the usage settles the ledger.
  B. FOUR ROUTING POLICIES ON THE 64-QUESTION EVAL - always-small, always-large,
     auto (escalate on refusal) and a naive question-length router, each measured for
     accuracy, tokens, MC and MC per correct answer. The numbers are what they are; the
     lesson draws the conclusions.
  C. THE ESCALATION BLIND SPOT - escalation only fires on a refusal; a confident wrong
     answer from the cheap model is NOT escalated. Counted, not guessed.
  D. THE LEDGER AND THE ROLLUP - one eval run through the ledger; the daily GROUP BY is
     what a bill (or a chargeback to a tenant) is made of.
  E. THE BUDGET GATE AS AN EVAL PLAYER - give the eval a 10 MC daily budget: which
     policies finish, which one hits 429 mid-run, and what the ledger says afterwards.

Prices are INVENTED MC (small 0.2 in / 1.0 out, large 1.0 in / 3.0 out per 1,000 tokens);
"small" and "large" are scripted stand-ins (retrieval depth + fixed rules), not models.
Correctness is citation-level: an answer is correct if it does not refuse and cites a gold
document from datasets/meridian_kb_questions.json; for the 8 unanswerable questions the
only correct answer is the stand-in's refusal string.

Run from examples/m16:   python cost_router_demo.py
Deterministic: fixed day, scripted models, no network, no timing in the output.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                       # so this runs from anywhere
sys.path.insert(0, str(HERE / "apps"))

import cost_router_api as C                          # noqa: E402
from offline_llm.fakechat import count_tokens as stand_in_count_tokens
from offline_rag.grounded_chat import REFUSAL        # noqa: E402
from offline_rag.kb_loader import load_questions    # noqa: E402

TEACH_NOW = 1900036800.0          # 18 Mar 2030, 04:00 UTC: the fixed teaching moment
TEACH_DAY = time.strftime("%Y-%m-%d", time.gmtime(TEACH_NOW))
WORK = HERE / "data" / "cost_demo"
WORK.mkdir(parents=True, exist_ok=True)
EMBEDDER = C.GloveAverageEmbedder()


def fresh_db(name: str):
    path = WORK / f"{name}.db"
    if path.exists():
        path.unlink()
    conn = C.open_db(path)
    C.build_index(conn, EMBEDDER)
    return conn


def is_correct(answer: str, gold_docs: list[str]) -> bool:
    """Citation-level correctness (disclosed limitation: a wrong sentence citing the right
    document still counts - the lesson says so, and the eval lesson grades properly)."""
    refused = answer.strip().startswith(REFUSAL)
    if not gold_docs:                              # the 8 unanswerable questions
        return refused
    if refused:
        return False
    m = re.search(r"\[([^\]]+)\]", answer)
    return bool(m) and m.group(1).split("#")[0] in gold_docs


# ---------------------------------------------------------------- A. estimate vs measured

def section_a(conn):
    print("A. ESTIMATE VS MEASURED: the GPT-2 tokenizer before, the usage field after")
    print("   (the stand-in's count_tokens() is a crude word/punctuation counter; a real")
    print("    provider counts with ITS tokenizer - the GPT-2 one here stands in for that)")
    questions = ["What is the refund request deadline?",
                 "A bank debit was rejected; what will follow?",
                 "What is the invoice due date, and what happens after a recurring "
                 "payment is declined?"]
    for q in questions:
        prompt = C.build_prompt(conn, EMBEDDER, "small", q)
        gpt2 = C.estimate_tokens(prompt)
        crude = stand_in_count_tokens(prompt)
        usage = C.ask_model(conn, EMBEDDER, "small", q)["usage"]
        print(f"   q: {q[:52]}...")
        print(f"      gpt2 estimate {gpt2:>4}   crude counter {crude:>4}   "
              f"usage field {usage['input_tokens']:>4}"
              f"   (gpt2 vs usage: {abs(gpt2 - usage['input_tokens']) / usage['input_tokens']:.0%})")
    # the by-hand arithmetic, on numbers this section just measured
    r = C.ask_model(conn, EMBEDDER, "large", questions[0])
    u = r["usage"]
    c = C.mc_cost("large", u["input_tokens"], u["output_tokens"])
    print(f"   by hand, the large call just made: {u['input_tokens']} in x 1.0/1000 "
          f"+ {u['output_tokens']} out x 3.0/1000")
    print(f"   = {u['input_tokens'] / 1000:.3f} + {u['output_tokens'] / 1000 * 3:.3f} "
          f"= {c:.3f} MC for ONE question - and the estimate is what lets the budget")
    print("   gate refuse BEFORE the call is ever made")


# ---------------------------------------------------------------- B. four policies on the eval

def section_b(conn, qs):
    print("\nB. FOUR ROUTING POLICIES ON THE 64-QUESTION EVAL (citation-level correctness)")
    results = {}
    for policy in ("always-small", "always-large", "auto"):
        n_ok = in_tok = out_tok = 0
        cost = 0.0
        for q in qs:
            r = C.run_policy(conn, EMBEDDER, policy, q["question"])
            u = r["result"]["usage"]
            in_tok += u["input_tokens"]; out_tok += u["output_tokens"]
            cost += C.mc_cost(r["model"], u["input_tokens"], u["output_tokens"])
            if r.get("escalated"):
                fu = r["first_usage"]
                in_tok += fu["input_tokens"]; out_tok += fu["output_tokens"]
                cost += C.mc_cost("small", fu["input_tokens"], fu["output_tokens"])
            n_ok += is_correct(r["result"]["answer"], q["gold_docs"])
        results[policy] = (n_ok, in_tok, out_tok, cost)
    # a naive router, for contrast: "long questions probably need the big model"
    T = 12
    n_ok = in_tok = out_tok = 0
    cost = 0.0
    for q in qs:
        model = "large" if len(q["question"].split()) > T else "small"
        r = C.ask_model(conn, EMBEDDER, model, q["question"])
        in_tok += r["usage"]["input_tokens"]; out_tok += r["usage"]["output_tokens"]
        cost += C.mc_cost(model, r["usage"]["input_tokens"], r["usage"]["output_tokens"])
        n_ok += is_correct(r["answer"], q["gold_docs"])
    results[f"naive-router(words>{T})"] = (n_ok, in_tok, out_tok, cost)

    print(f"   {'policy':<24} {'correct':>9} {'in':>7} {'out':>6} {'MC':>9} {'MC/correct':>11}")
    for policy, (n_ok, in_tok, out_tok, cost) in results.items():
        per = cost / n_ok if n_ok else float("inf")
        print(f"   {policy:<24} {n_ok:>5}/64 {in_tok:>7} {out_tok:>6} {cost:>9.2f} {per:>11.3f}")
    small, large, auto = results["always-small"], results["always-large"], results["auto"]
    avg_in, avg_out = large[1] / 64, large[2] / 64
    print(f"   by hand, one AVERAGE large request: {avg_in:.0f} in x 1.0/1000 + "
          f"{avg_out:.0f} out x 3.0/1000 = {avg_in / 1000:.3f} + {avg_out / 1000 * 3:.3f} "
          f"= {C.mc_cost('large', round(avg_in), round(avg_out)):.3f} MC")
    print(f"   large buys {large[0] - small[0]} extra correct answers for "
          f"{large[3] / small[3]:.1f}x the bill")
    print(f"   escalation buys {auto[0] - small[0]} extra correct answers for "
          f"{auto[3] / small[3]:.1f}x the bill - and never pays the large price unless")
    print("   the cheap model ADMITTED it had nothing. Which policy is 'best' depends on")
    print("   what a correct answer is worth: that is a product decision, not a code one")
    return results


# ---------------------------------------------------------------- C. escalation blind spot

def section_c(conn, qs):
    print("\nC. THE ESCALATION BLIND SPOT: a confident wrong answer is never escalated")
    wrong_confident = refusals = 0
    examples = []
    for q in qs:
        r = C.ask_model(conn, EMBEDDER, "small", q["question"])
        if r["answer"].startswith(REFUSAL):
            refusals += 1
        elif not is_correct(r["answer"], q["gold_docs"]):
            wrong_confident += 1
            if len(examples) < 2:
                examples.append((q["question"], r["answer"][:56]))
    print(f"   of 64 questions, small refuses on {refusals} (escalation would fire there) but")
    print(f"   answers confidently and WRONGLY on {wrong_confident} - those get no second chance:")
    for q, a in examples:
        print(f"     '{q[:56]}' -> small: {a}")
    print("   a refusal is a usable signal precisely because the stand-in refuses honestly;")
    print("   a real model's confidence is cheaper to obtain and much less trustworthy")


# ---------------------------------------------------------------- D. ledger and rollup

def section_d(conn, qs):
    print("\nD. THE LEDGER AND THE ROLLUP: one eval run, billed")
    for i, q in enumerate(qs):
        r = C.run_policy(conn, EMBEDDER, "auto", q["question"])
        u = r["result"]["usage"]
        C.record_usage(conn, tenant_id="acme", model=r["model"],
                       input_tokens=u["input_tokens"], output_tokens=u["output_tokens"],
                       now=TEACH_NOW + i * 60.0)          # one question a minute, same day
        if r.get("escalated"):
            fu = r["first_usage"]
            C.record_usage(conn, tenant_id="acme", model="small",
                           input_tokens=fu["input_tokens"], output_tokens=fu["output_tokens"],
                           now=TEACH_NOW + i * 60.0)
    print(f"   64 questions under 'auto' for tenant acme, {TEACH_DAY}:")
    rows = C.rollup(conn, TEACH_DAY, "acme")
    for row in rows:
        print(f"     model={row['model']:<5} calls={row['calls']:>3}  in={row['in_tok']:>6} "
              f"out={row['out_tok']:>4}  mc={row['mc']:.3f}")
    total = sum(row["mc"] for row in rows)
    ledger = conn.execute("SELECT COUNT(*), SUM(mc_cost) FROM usage").fetchone()
    print(f"   rollup total {total:.3f} MC; ledger rows {ledger[0]}, ledger total {ledger[1]:.3f} MC")
    print("   they match because the rollup is a GROUP BY over the same rows - the rollup is")
    print("   the bill's shape, the ledger is its proof")


# ---------------------------------------------------------------- E. budget as an eval player

def section_e(qs):
    print("\nE. THE BUDGET GATE AS AN EVAL PLAYER: a 10 MC daily budget per tenant")
    db_path = WORK / "e.db"
    for policy in ("always-small", "always-large", "auto"):
        if db_path.exists():
            db_path.unlink()
        conn = C.open_db(db_path)
        C.build_index(conn, EMBEDDER)
        conn.execute("INSERT INTO budgets(tenant_id, daily_mc) VALUES('acme', 10.0)")
        conn.commit()
        n_ok = refused = escalations = 0
        spent = 0.0
        for q in qs:
            # the gate estimate must use the FIRST model's rates: an always-large request
            # priced at small rates would slip through the gate (the app got this right;
            # this section repeats the same rule)
            first_model = "large" if policy == "always-large" else "small"
            prompt = C.build_prompt(conn, EMBEDDER, first_model, q["question"])
            est = C.estimate_tokens(prompt) + 40          # same output allowance as the app
            try:
                C.check_budget(conn, "acme", C.mc_cost(first_model, est, 40), TEACH_NOW)
            except C.BudgetExceeded:
                refused += 1
                continue
            r = C.run_policy(conn, EMBEDDER, policy, q["question"])
            u = r["result"]["usage"]
            spent += C.record_usage(conn, tenant_id="acme", model=r["model"],
                                    input_tokens=u["input_tokens"],
                                    output_tokens=u["output_tokens"], now=TEACH_NOW)
            if r.get("escalated"):
                escalations += 1
                fu = r["first_usage"]
                spent += C.record_usage(conn, tenant_id="acme", model="small",
                                        input_tokens=fu["input_tokens"],
                                        output_tokens=fu["output_tokens"], now=TEACH_NOW)
            n_ok += is_correct(r["result"]["answer"], q["gold_docs"])
        conn.close()
        print(f"   {policy:<13} answered {64 - refused:>2}/64 (429s: {refused:>2}), "
              f"escalations {escalations:>2}, correct {n_ok:>2}, "
              f"spent {spent:.2f} MC of 10.00 MC")
    if db_path.exists():
        db_path.unlink()
    print("   read the auto row's spend too: it can END above 10.00 because this demo gates")
    print("   only the FIRST call - the ungated escalations are the overshoot, which is")
    print("   exactly the hole the app's on_escalate hook closes. Read the always-large row")
    print("   twice as well: the gate stopped the run MID-EVAL. A budget converts a cost")
    print("   curve into an outage - which is exactly what it is for, and exactly why the")
    print("   routing decision is a capacity decision, not a pricing one")


def main():
    print("cost_router_demo: routing, token tracking and cost - measured, offline, deterministic")
    print(f"(INVENTED prices in MC per 1,000 tokens; scripted stand-in models; day {TEACH_DAY})\n")
    conn = fresh_db("cost_demo")
    qs = load_questions()
    section_a(conn)
    section_b(conn, qs)
    section_c(conn, qs)
    conn.close()
    conn = fresh_db("ledger")          # a clean ledger for section D
    section_d(conn, qs)
    conn.close()
    section_e(qs)
    print("\nno real prices, no real models, no network - and every number above is from a run")


if __name__ == "__main__":
    main()
