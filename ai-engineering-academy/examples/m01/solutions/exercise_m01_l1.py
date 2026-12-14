"""
Reference solution for Module 1 / Lesson 1 exercise.   Run from examples/m01:   python3 solutions/exercise_m01_l1.py

Part A  the best rule a person can write in a few minutes, scored on the same test tickets
Part B  a learning curve: how much data does the learned model need?
Part C  read the tickets the learned model misses, and decide who is wrong, the model or the label
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rule_vs_learned import evaluate, learned_predict, load, split, train, words   # noqa: E402

rows = load()
train_rows, test_rows = split(rows)

# ---- Part A: a better hand-written rule. A person looks at urgent tickets and writes down what they notice.
BETTER = {"down", "outage", "errors", "failing", "missing", "deleted", "charged", "twice", "login", "nothing", "loads", "log"}


def better_rule(text):
    return int(bool(words(text) & BETTER))


print("Part A: rules vs the learned model, same 200 test tickets")
evaluate("baseline", lambda t: 0, test_rows)
evaluate("better rule", better_rule, test_rows)
evaluate("learned", lambda t: learned_predict(t, train(train_rows)), test_rows)
print("  A person can get close with enough effort. The cost is that every new kind of problem needs a new edit,\n"
      "  and nobody is checking the list against new data.\n")

# ---- Part B: learning curve
print("Part B: test accuracy and recall as the model sees more training tickets")
for n in (5, 10, 20, 50, 100, 400, 800):
    model = train(train_rows[:n])
    tp = sum(1 for t, l in test_rows if l == 1 and learned_predict(t, model))
    pos = sum(l for _, l in test_rows)
    acc = sum(learned_predict(t, model) == l for t, l in test_rows) / len(test_rows)
    print(f"  trained on {n:>3} tickets: accuracy {acc:5.1%}   urgent caught {tp:>2}/{pos}")
print()

# ---- Part C: who is wrong?
model = train(train_rows)
print("Part C: every urgent-labelled test ticket the model scored as not urgent")
misses = [t for t, l in test_rows if l == 1 and not learned_predict(t, model)]
for t in misses:
    print(f"  labelled urgent: {t!r}")
print(f"  {len(misses)} tickets. Read them: do they describe an emergency? If not, the LABEL is wrong, not the model,\n"
      f"  and no model can be better than its labels allow.")
