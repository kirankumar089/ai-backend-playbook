"""
Module 1 / Lesson 1 - a rule you write by hand, against a rule a program finds in data.

Task: decide whether a support ticket is urgent.
  1. baseline : always answer "not urgent"            (the thing any model must beat)
  2. rule     : keywords a person thought of          (traditional programming)
  3. learned  : a word-score table found by counting  (the simplest possible machine learning)

Only the standard library is used. Run make_tickets.py first.
"""
import csv
import math
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 7
TRAIN_SHARE = 0.8

KEYWORDS = {"urgent", "asap", "critical", "emergency", "immediately"}   # chosen by a person


def words(text):
    """Features: the set of distinct lower-case words in a ticket."""
    return set(text.lower().replace(":", " ").replace(",", " ").split())


def load():
    with (ROOT / "datasets" / "tickets_synthetic.csv").open(newline="", encoding="utf-8") as f:
        return [(r["text"], int(r["urgent"])) for r in csv.DictReader(f)]


def split(rows):
    rows = rows[:]
    random.Random(SEED).shuffle(rows)             # shuffle once, then cut: no overlap by position
    cut = int(len(rows) * TRAIN_SHARE)
    return rows[:cut], rows[cut:]


# ---------------------------------------------------------------- 2. the hand-written rule
def rule_predict(text):
    return int(bool(words(text) & KEYWORDS))


# ---------------------------------------------------------------- 3. learning = counting
def train(rows):
    """Return (weights, bias). Training only counts words in urgent vs other tickets."""
    n_urgent = sum(label for _, label in rows)
    n_other = len(rows) - n_urgent
    in_urgent, in_other = Counter(), Counter()
    for text, label in rows:
        (in_urgent if label else in_other).update(words(text))
    weights = {}
    for w in set(in_urgent) | set(in_other):
        p_urgent = (in_urgent[w] + 1) / (n_urgent + 2)    # +1, +2: never take log(0)
        p_other = (in_other[w] + 1) / (n_other + 2)
        weights[w] = math.log(p_urgent / p_other)         # > 0: towards urgent, < 0: away
    bias = math.log((n_urgent + 1) / (n_other + 1))   # urgent is rarer: start doubtful
    return weights, bias


def score(text, weights, bias):
    return bias + sum(weights.get(w, 0.0) for w in words(text))   # unseen words add 0


def learned_predict(text, model):
    weights, bias = model
    return int(score(text, weights, bias) > 0)


# ---------------------------------------------------------------- measuring
def evaluate(name, predict, rows):
    tp = fp = fn = tn = 0
    for text, label in rows:
        p = predict(text)
        tp += p == 1 and label == 1
        fp += p == 1 and label == 0
        fn += p == 0 and label == 1
        tn += p == 0 and label == 0
    accuracy = (tp + tn) / len(rows)
    precision = tp / (tp + fp) if tp + fp else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    print(f"{name:<9} accuracy {accuracy:5.1%}   urgent caught (recall) {recall:5.1%}   "
          f"flagged that were urgent (precision) {precision:5.1%}   missed {fn:>3}   false alarms {fp:>3}")


def main():
    rows = load()
    train_rows, test_rows = split(rows)
    n_urgent = sum(l for _, l in test_rows)
    print(f"{len(rows)} tickets: {len(train_rows)} to learn from, {len(test_rows)} held back for testing "
          f"({n_urgent} of them urgent)\n")

    model = train(train_rows)
    print("Measured on the held-back test tickets:")
    evaluate("baseline", lambda t: 0, test_rows)
    evaluate("rule", rule_predict, test_rows)
    evaluate("learned", lambda t: learned_predict(t, model), test_rows)

    # ---- two checks that stop us believing the numbers above too quickly
    seen = {t for t, _ in train_rows}
    fresh = [(t, l) for t, l in test_rows if t not in seen]
    print(f"\nCheck 1: {len(test_rows) - len(fresh)} of the {len(test_rows)} test tickets have exactly the same text as a training ticket.")
    print(f"         Scoring only the {len(fresh)} whose text the model has never seen:")
    evaluate("baseline", lambda t: 0, fresh)
    evaluate("rule", rule_predict, fresh)
    evaluate("learned", lambda t: learned_predict(t, model), fresh)

    misses = [t for t, l in test_rows if l == 1 and not learned_predict(t, model)]
    print(f"\nCheck 2: the learned model missed {len(misses)} urgent tickets. Read them:")
    for t in misses[:5]:
        print(f"         labelled urgent: {t!r}")

    weights, bias = model
    # ties are broken alphabetically, so the printout is identical on every run (set order changes with Python's string hashing)
    towards = sorted(weights.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    away = sorted(weights.items(), key=lambda kv: (kv[1], kv[0]))[:8]
    print(f"\nThe model has {len(weights)} learned numbers (one per word) plus a bias of {bias:.2f}.")
    print("Words pushing hardest towards urgent:  " + ", ".join(f"{w} ({v:+.1f})" for w, v in towards))
    print("Words pushing hardest away from urgent: " + ", ".join(f"{w} ({v:+.1f})" for w, v in away))

    print("\nTwo tickets typed by hand:")
    for text in ["the whole site is down", "our checkout page is borked, customers cannot pay"]:
        s = score(text, weights, bias)
        known = [w for w in words(text) if w in weights]
        print(f"  {text!r}\n    score {s:+.2f} -> {'URGENT' if s > 0 else 'not urgent'}   "
              f"(knows {len(known)} of its {len(words(text))} words; this exact text was in the training tickets: "
              f"{'yes' if text in seen else 'no'})")


if __name__ == "__main__":
    main()
