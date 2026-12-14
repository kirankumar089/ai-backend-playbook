"""
Module 1 - predictive versus generative, in 40 lines.

A PREDICTIVE model maps an input to a label from a fixed list ("urgent" or not). A GENERATIVE model produces new content: it
learns which word tends to follow which, then writes by repeatedly asking "what comes next?" and sampling an answer.
This toy learns word-to-next-word counts from the synthetic tickets in datasets/tickets_synthetic.csv and writes new tickets.
It is the same loop a large language model runs, with a lookup table instead of a neural network (Module 9).
"""
import random
from collections import Counter, defaultdict

from rule_vs_learned import load

START, END = "<start>", "<end>"


def train_bigrams(texts):
    nxt = defaultdict(Counter)
    for t in texts:
        words = [START] + t.lower().split() + [END]
        for a, b in zip(words, words[1:]):
            nxt[a][b] += 1
    return nxt


def generate(nxt, rng, max_words=14):
    out, cur = [], START
    while len(out) < max_words:
        options = nxt[cur]
        cur = rng.choices(list(options), weights=list(options.values()))[0]      # sample in proportion to how often it was seen
        if cur == END:
            break
        out.append(cur)
    return " ".join(out)


def main():
    rows = load()
    texts = [t for t, _ in rows]
    nxt = train_bigrams(texts)
    print(f"learned {sum(len(c) for c in nxt.values())} (word -> next word) pairs from {len(texts)} tickets\n")
    print("After 'the', the next word was:", dict(nxt["the"].most_common(4)), "...")
    print("After 'is', the next word was: ", dict(nxt["is"].most_common(4)))
    print("\nThree invented tickets (seed 3), and whether the exact text exists in the data:")
    rng = random.Random(3)
    seen = set(texts)
    for _ in range(3):
        g = generate(nxt, rng)
        print(f"  {g}\n      exact text in the training data: {'yes' if g in seen else 'no, newly invented'}")
    new = sum(generate(nxt, rng) not in seen for _ in range(200))
    print(f"\nOf 200 more generated tickets, {new} were never in the training data.")
    print("Generated text can be new and still be nonsense: the table knows which word follows which, and nothing about meaning.")


if __name__ == "__main__":
    main()
