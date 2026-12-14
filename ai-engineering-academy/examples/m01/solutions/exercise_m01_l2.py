"""
Reference solution for Module 1 / Lesson 2 exercise.   Run from examples/m01:   python solutions/exercise_m01_l2.py

Part A  count parameters by hand, then check the hand count against code
Part B  chain a generative model into a predictive one: write tickets, then ask the Lesson 1 model whether they are urgent
Part C  the same generator with a longer memory (two previous words), and what it costs
"""
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bigram_generator import END, START, generate, train_bigrams   # noqa: E402
from rule_vs_learned import learned_predict, load, split, train   # noqa: E402
from scale_ladder import mlp_params                                  # noqa: E402

print("Part A: parameters of a fully connected network [inputs, hidden..., outputs]")
for layers in ([114, 16, 1], [114, 64, 32, 1], [114, 1]):
    by_hand = sum(a * b + b for a, b in zip(layers, layers[1:]))
    print(f"  {str(layers):<18} {mlp_params(layers):>6} parameters   (the same count written out: {by_hand})")
print("  [114, 1] is a single neuron reading 114 inputs: 114 weights + 1 bias = 115, exactly the size of the Lesson 1 counting model.\n")

print("Part B: generate 1,000 tickets, then classify them with the model trained in Lesson 1")
rows = load()
texts = [t for t, _ in rows]
real_urgent = sum(l for _, l in rows) / len(rows)
model = train(split(rows)[0])
nxt = train_bigrams(texts)
rng = random.Random(5)
made = [generate(nxt, rng) for _ in range(1000)]
flagged = sum(learned_predict(g, model) for g in made)
print(f"  real tickets labelled urgent: {real_urgent:.1%}")
print(f"  generated tickets the model calls urgent: {flagged / len(made):.1%}")
print("  A generator that only learned which word follows which has mixed phrases from urgent and ordinary tickets.\n  Sample of generated tickets the model calls URGENT:")
for g in [g for g in made if learned_predict(g, model)][:3]:
    print(f"    {g}")


def train_trigrams(texts):
    nxt3 = defaultdict(Counter)
    for t in texts:
        w = [START, START] + t.lower().split() + [END]
        for a, b, c in zip(w, w[1:], w[2:]):
            nxt3[(a, b)][c] += 1
    return nxt3


def generate3(nxt3, rng, max_words=14):
    out, ctx = [], (START, START)
    while len(out) < max_words:
        options = nxt3[ctx]
        w = rng.choices(list(options), weights=list(options.values()))[0]
        if w == END:
            break
        out.append(w)
        ctx = (ctx[1], w)
    return " ".join(out)


print("\nPart C: remember two previous words instead of one")
nxt3 = train_trigrams(texts)
seen = set(texts)
rng = random.Random(5)
made3 = [generate3(nxt3, rng) for _ in range(1000)]
print(f"  table entries: one-word memory {sum(len(c) for c in nxt.values())}, two-word memory {sum(len(c) for c in nxt3.values())}")
print(f"  generated tickets that are exact copies of a training ticket: one-word {sum(g in seen for g in made) / 10:.1f}%, two-word {sum(g in seen for g in made3) / 10:.1f}%")
print(f"  generated tickets the model calls urgent: one-word {flagged / 10:.1f}%, two-word {sum(learned_predict(g, model) for g in made3) / 10:.1f}%")
print("  A longer memory copies more of what it saw and invents less. Large language models push this idea very far,\n  with a learned function instead of a table, which is why they can both generalise and memorise.")
