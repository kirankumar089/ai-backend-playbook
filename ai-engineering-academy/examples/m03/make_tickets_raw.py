"""
Module 3 - the raw support-ticket export that Meridian stage 1 cleans.   SYNTHETIC: every ticket is invented.

A real export is never tidy, so this one is dirty on purpose, and because we planted every problem we know the exact
count of each. That is what lets a lesson check "did my cleaning find them all?" instead of hoping.

Writes   datasets/tickets_raw.csv          the dirty export (UTF-8, comma separated, header row)
         datasets/tickets_raw_truth.json   the planted problems and their exact counts (a spoiler: open it after you try)

Planted problems
  - exact duplicate rows                                  (a double-submitted form)
  - same ticket_id with a different channel               (a ticket logged twice by two people)
  - the plan column in several spellings and with stray spaces ("Pro", "PRO", " pro ")
  - created_at in two formats: ISO "2026-03-14 09:12:00" and day-first "14/03/2026 09:12"
  - missing values of three different kinds: never recorded, not yet happened (open tickets), declined to answer
  - impossible values: negative first-response times
  - sentinel values: satisfaction 9 meaning "declined to answer"
  - unit errors: resolution time entered in minutes instead of hours (60 times too big)
"""
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 11
N_UNIQUE = 2000
N_EXACT_DUPLICATES = 60
N_CONFLICTING_DUPLICATES = 20
N_UNIT_ERRORS = 12
N_NEGATIVE_RESPONSE = 6
START = datetime(2026, 1, 5, 8, 0, 0)         # a Monday
DAYS = 120

PLANS = ["free", "pro", "enterprise"]
PLAN_WEIGHTS = [0.55, 0.33, 0.12]
CHANNELS = ["email", "chat", "phone"]
CATEGORIES = ["billing", "login", "bug", "feature", "other"]
PRIORITIES = ["low", "normal", "high", "urgent"]
PRIORITY_WEIGHTS = [0.25, 0.50, 0.19, 0.06]
MEDIAN_HOURS = {"low": 60.0, "normal": 30.0, "high": 12.0, "urgent": 4.0}      # how long the typical ticket takes
RESPONSE_MIN = {"free": 240.0, "pro": 90.0, "enterprise": 20.0}                # typical first reply, by plan
COUNTRIES = ["IN", "US", "GB", "DE", "SG", "AU", "BR"]
SUBJECTS = {
    "billing": ["Invoice shows the wrong amount", "Charged twice this month", "How do I update my card"],
    "login": ["Cannot log in after password reset", "Two-factor code never arrives", "Locked out of my account"],
    "bug": ["Export button does nothing", "Dashboard shows an error", "Report page is very slow"],
    "feature": ["Please add a dark mode", "Can we sort the table by date", "Request: bulk user import"],
    "other": ["Question about the pro plan", "How do I invite a teammate", "Thanks for the quick fix"],
}


def messy_plan(rng, plan):
    r = rng.random()
    if r < 0.06:
        return plan.upper()
    if r < 0.12:
        return plan.capitalize()
    if r < 0.16:
        return " " + plan + " "
    return plan


def build():
    rng = random.Random(SEED)
    rows, truth = [], {"seed": SEED}
    ids = [f"T-{i:05d}" for i in range(1, N_UNIQUE + 1)]
    for tid in ids:
        # busier on weekdays, and in the morning
        while True:
            day = rng.randrange(DAYS)
            when = START + timedelta(days=day, minutes=rng.randrange(0, 600))
            if when.weekday() < 5 or rng.random() < 0.25:
                break
        plan = rng.choices(PLANS, PLAN_WEIGHTS)[0]
        priority = rng.choices(PRIORITIES, PRIORITY_WEIGHTS)[0]
        category = rng.choice(CATEGORIES)
        hours = round(MEDIAN_HOURS[priority] * rng.lognormvariate(0, 0.6), 2)
        response = round(RESPONSE_MIN[plan] * rng.lognormvariate(0, 0.5), 1)
        status = "open" if rng.random() < 0.15 else "closed"
        row = dict(
            ticket_id=tid, created_at=when, customer_id=f"C{rng.randrange(1, 401):04d}", plan=plan, channel=rng.choice(CHANNELS),
            category=category, priority=priority, subject=rng.choice(SUBJECTS[category]), first_response_min=response,
            resolution_hours=hours, status=status,
            # unhappy customers wait longer: satisfaction falls as resolution time rises
            satisfaction=max(1, min(5, round(5.2 - 0.9 * (hours / MEDIAN_HOURS["normal"]) + rng.gauss(0, 0.7)))),
            country=rng.choice(COUNTRIES))
        rows.append(row)

    # --- plant the problems, remembering exactly what we planted
    truth["n_unique_tickets"] = len(rows)
    closed = [r for r in rows if r["status"] == "closed"]
    unit_error_ids = [r["ticket_id"] for r in rng.sample(closed, N_UNIT_ERRORS)]
    for r in rows:
        if r["ticket_id"] in unit_error_ids:
            r["resolution_hours"] = round(r["resolution_hours"] * 60, 2)           # minutes, mislabelled as hours
    truth["unit_error_ticket_ids"] = sorted(unit_error_ids)

    for r in rows:
        if r["status"] == "open":
            r["resolution_hours"] = None                                           # not yet happened
            r["satisfaction"] = None
        elif rng.random() < 0.55:
            r["satisfaction"] = None                                               # never answered the survey
        elif rng.random() < 0.10:
            r["satisfaction"] = 9                                                  # sentinel: declined to answer
    truth["n_open_tickets"] = sum(1 for r in rows if r["status"] == "open")

    for r in rng.sample(rows, N_NEGATIVE_RESPONSE):
        r["first_response_min"] = -round(rng.uniform(1, 30), 1)                    # clock skew between two systems
    truth["n_negative_first_response"] = sum(1 for r in rows if r["first_response_min"] is not None and r["first_response_min"] < 0)
    for r in rng.sample(rows, int(0.05 * len(rows))):
        r["first_response_min"] = None                                             # never recorded
    for r in rng.sample(rows, int(0.03 * len(rows))):
        r["country"] = None

    truth["true_plan_counts"] = {p: sum(1 for r in rows if r["plan"] == p) for p in PLANS}
    day_first_ids = {r["ticket_id"] for r in rng.sample(rows, int(0.08 * len(rows)))}
    truth["n_day_first_dates"] = len(day_first_ids)

    # --- render to strings (the file only ever contains text)
    def render(r):
        out = dict(r)
        out["created_at"] = r["created_at"].strftime("%d/%m/%Y %H:%M") if r["ticket_id"] in day_first_ids else r["created_at"].strftime("%Y-%m-%d %H:%M:%S")
        out["plan"] = messy_plan(rng, r["plan"])
        if rng.random() < 0.05:
            out["subject"] = "  " + r["subject"] + " "
        for k in ("first_response_min", "resolution_hours", "satisfaction", "country"):
            out[k] = "" if r[k] is None else r[k]
        return out
    rendered = [render(r) for r in rows]
    truth["n_messy_plan_spellings"] = sum(1 for r in rendered if r["plan"] not in PLANS)

    # --- duplicates, inserted at random positions
    for r in rng.sample(rendered, N_EXACT_DUPLICATES):
        rendered.insert(rng.randrange(len(rendered) + 1), dict(r))
    conflicting = []
    for r in rng.sample([x for x in rendered if x["ticket_id"] not in {y["ticket_id"] for y in conflicting}], N_CONFLICTING_DUPLICATES):
        c = dict(r)
        c["channel"] = rng.choice([ch for ch in CHANNELS if ch != r["channel"]])
        conflicting.append(c)
        rendered.insert(rng.randrange(len(rendered) + 1), c)
    truth["n_exact_duplicate_rows"] = N_EXACT_DUPLICATES
    truth["n_conflicting_duplicate_rows"] = N_CONFLICTING_DUPLICATES
    truth["n_rows_in_file"] = len(rendered)
    truth["note"] = ("An exact duplicate is a repeated row. A conflicting duplicate repeats a ticket_id but differs in channel. "
                     "If a sampled row was already duplicated, counts in the file can differ by a few from these; the numbers here describe what was planted.")
    return rendered, truth


def main():
    rendered, truth = build()
    fields = list(rendered[0].keys())
    out = ROOT / "datasets" / "tickets_raw.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rendered)
    (ROOT / "datasets" / "tickets_raw_truth.json").write_text(json.dumps(truth, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rendered)} rows x {len(fields)} columns to {out.relative_to(ROOT)}")
    for k, v in truth.items():
        if k not in ("note", "unit_error_ticket_ids"):
            print(f"  planted: {k} = {v}")


if __name__ == "__main__":
    main()
