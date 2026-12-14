"""
Module 1 / Lesson 1 - generate the synthetic support tickets used by Meridian.

Every ticket is invented. The generator is deterministic (fixed seed), so you get exactly the same file as the lesson.
Writes:
  datasets/tickets_synthetic.csv     id, text, urgent        (urgent is 1 or 0)

The data is built to contain the situations a hand-written rule struggles with:
  - urgent tickets that never use the word "urgent"        ("the whole site is down")
  - harmless tickets that DO use it                        ("not urgent but ...")
  - a few percent of labels that are simply wrong, as happens when people label data
It is a teaching dataset. A result on it shows whether the CODE works. It says nothing about how often a real rule
or a real model would succeed on real tickets.
"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 7
N_TICKETS = 1000
URGENT_SHARE = 0.20
LABEL_NOISE = 0.05          # share of tickets whose label is flipped

URGENT_CORES = [
    "the whole site is down", "nobody on our team can log in", "customers were charged twice",
    "payments are failing with errors", "we have an outage and nothing loads", "the export deleted our records",
    "the api returns errors for every request", "our data is missing after the update",
]
NORMAL_CORES = [
    "how do I change the colour of my dashboard", "please add a dark mode option", "question about the invoice format",
    "the logo on the login page looks blurry", "can you explain how the export feature works",
    "feature request: sort the table by date", "how do I reset my password", "the report page is a little slow today",
    "thanks for the quick fix last week", "can I invite a new teammate to our workspace",
]
URGENT_FLAGS = ["urgent: ", "asap ", "critical: ", "please help immediately, "]          # used by SOME urgent tickets
NORMAL_FLAGS = ["not urgent but ", "no rush, ", "when you have time, ", "just curious, ", "could you reply asap, "]
GREETINGS = ["", "", "hi team, ", "hello, ", "good morning, "]
SUFFIXES = ["", "", " thanks", " thank you", " please advise", " we use the pro plan", " on chrome", " since yesterday"]


def make_ticket(rng, urgent):
    core = rng.choice(URGENT_CORES if urgent else NORMAL_CORES)
    flag = ""
    if urgent and rng.random() < 0.35:
        flag = rng.choice(URGENT_FLAGS)
    if not urgent and rng.random() < 0.25:
        flag = rng.choice(NORMAL_FLAGS)
    return f"{rng.choice(GREETINGS)}{flag}{core}{rng.choice(SUFFIXES)}"


def main():
    rng = random.Random(SEED)
    rows = []
    for i in range(N_TICKETS):
        urgent = rng.random() < URGENT_SHARE
        text = make_ticket(rng, urgent)
        label = int(urgent)
        if rng.random() < LABEL_NOISE:
            label = 1 - label
        rows.append((i, text, label))

    out_csv = ROOT / "datasets" / "tickets_synthetic.csv"
    out_csv.parent.mkdir(exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "text", "urgent"])
        w.writerows(rows)

    n_urgent = sum(r[2] for r in rows)
    print(f"wrote {len(rows)} tickets to {out_csv.relative_to(ROOT)}  ({n_urgent} labelled urgent, {len(rows) - n_urgent} not)")


if __name__ == "__main__":
    main()
