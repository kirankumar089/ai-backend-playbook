"""
Module 1 / Lesson 1 - the learning step done on five tickets you can check with a pencil.

Uses the same train() and score() as rule_vs_learned.py, then shows the arithmetic for one word.
"""
import math

from rule_vs_learned import score, train, words

TICKETS = [
    ("site is down", 1),
    ("payments are down", 1),
    ("how do I reset password", 0),
    ("can I add dark mode", 0),
    ("invoice question", 0),
]

weights, bias = train(TICKETS)
n_urgent = sum(l for _, l in TICKETS)
n_other = len(TICKETS) - n_urgent

print(f"{n_urgent} urgent tickets, {n_other} other tickets, bias = ln(({n_urgent}+1)/({n_other}+1)) = {bias:+.3f}\n")
for w in ["down", "is", "i", "reset"]:
    cu = sum(w in words(t) for t, l in TICKETS if l)
    co = sum(w in words(t) for t, l in TICKETS if not l)
    p_u, p_o = (cu + 1) / (n_urgent + 2), (co + 1) / (n_other + 2)
    print(f"{w!r:8} in {cu} urgent, {co} other   "
          f"P(urgent)=({cu}+1)/({n_urgent}+2)={p_u:.3f}  "
          f"P(other)=({co}+1)/({n_other}+2)={p_o:.3f}  "
          f"weight=ln({p_u / p_o:.3f})={math.log(p_u / p_o):+.3f}")

print()
for text in ["is down", "can I reset"]:
    parts = " ".join(f"{weights.get(w, 0):+.3f}" for w in sorted(words(text)))
    print(f"{text!r:14} score = {bias:+.3f} (bias) {parts}  =  {score(text, weights, bias):+.3f}  ->  "
          f"{'URGENT' if score(text, weights, bias) > 0 else 'not urgent'}")
