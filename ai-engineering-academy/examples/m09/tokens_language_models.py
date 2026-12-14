"""Visible next-token prediction and a longer-memory count model (synthetic text only)."""
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.toylm import END, START, ToyLM, entropy_bits, load_texts, make_model, tokenize


def train_trigrams(texts):
    table = defaultdict(Counter)
    for text in texts:
        words = [START, START] + tokenize(text) + [END]
        for a, b, c in zip(words, words[1:], words[2:]):
            table[(a, b)][c] += 1
    return table


def generate_trigrams(table, rng, max_tokens=14):
    context = (START, START)
    output = []
    for _ in range(max_tokens):
        counts = table[context]
        choices = sorted(counts)
        token = rng.choices(choices, weights=[counts[t] for t in choices])[0]
        if token == END:
            break
        output.append(token)
        context = (context[1], token)
    return " ".join(output)


def main():
    model = make_model()
    probs = model.next_probs("the")
    print("Synthetic support-ticket corpus; context is the previous token: the")
    print("top next tokens (token: probability):")
    for token, probability in sorted(probs.items(), key=lambda item: (-item[1], item[0]))[:5]:
        print(f"  {token}: {probability:.3f}")
    print(f"  total probability: {sum(probs.values()):.3f}")
    h = entropy_bits(probs)
    print(f"uncertainty: {h:.2f} bits; perplexity intuition: 2**{h:.2f} = {2 ** h:.2f} equally likely choices")
    counts = model.counts["the"]
    print(f"hand check: P(export | the) = {counts['export']}/{sum(counts.values())} = {probs['export']:.3f}")
    print(f"one seeded continuation: {model.generate(random.Random(11), prompt='the', max_tokens=8)}")

    texts = load_texts()
    tri = train_trigrams(texts)
    bi_entries = sum(len(row) for row in model.counts.values())
    tri_entries = sum(len(row) for row in tri.values())
    samples = 200
    bigram_copies = sum(model.generate(random.Random(seed), max_tokens=14) in texts for seed in range(samples))
    trigram_copies = sum(generate_trigrams(tri, random.Random(seed)) in texts for seed in range(samples))
    print(f"one-token table entries: {bi_entries}; two-token-context table entries: {tri_entries}")
    print(f"among {samples} fixed-seed samples, exact training-text copies: bigram {bigram_copies}; trigram {trigram_copies}")
    print(f"seeded sample not in training data: {model.generate(random.Random(1), max_tokens=14)}")
    print("This is a mechanism demo on invented tickets, not a quality comparison.")


if __name__ == "__main__":
    main()
