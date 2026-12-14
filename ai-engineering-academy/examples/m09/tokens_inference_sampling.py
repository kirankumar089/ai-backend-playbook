"""Run the transparent sampling knobs and show a meaningless generated sequence."""
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.toylm import entropy_bits, load_texts, make_model, tokenize


def training_bigram_counts(texts):
    counts = defaultdict(Counter)
    for text in texts:
        words = tokenize(text)
        for a, b in zip(words, words[1:]):
            counts[a][b] += 1
    return counts


def show_distribution(name, probs):
    print(name)
    for word, p in sorted(probs.items(), key=lambda item: (-item[1], item[0]))[:6]:
        print(f"  {word}: {p:.3f}")
    print(f"  entropy: {entropy_bits(probs):.2f} bits")


def main():
    model = make_model()
    base = model.next_probs("the")
    show_distribution("raw distribution after 'the':", base)
    show_distribution("temperature 0.5:", model.apply_temperature(base, 0.5))
    show_distribution("temperature 2.0:", model.apply_temperature(base, 2.0))
    show_distribution("top-k 3:", model.top_k(base, 3))
    show_distribution("top-p 0.5:", model.top_p(base, 0.5))
    print("samples (fixed seeds; stand-in only):")
    settings = [("greedy", {"temperature": 0}), ("temperature 1", {"temperature": 1}),
                ("top-k 3", {"temperature": 1, "top_k": 3}),
                ("top-p 0.5", {"temperature": 1, "top_p": 0.5})]
    for i, (name, kwargs) in enumerate(settings):
        print(f"  {name}: {model.generate(random.Random(20 + i), prompt='the', max_tokens=12, **kwargs)}")
    texts = load_texts()
    fluent = model.generate(random.Random(29), max_tokens=14)
    words = tokenize(fluent)
    pairs = list(zip(words, words[1:]))
    bi = training_bigram_counts(texts)
    seen = sum(1 for a, b in pairs if bi[a][b] > 0)
    print(f"fluent sample (seed 29) that is not one of the {len(texts)} training texts: {fluent}")
    print(f"its adjacent token pairs seen somewhere in training: {seen} of {len(pairs)}")
    print("truth check: the sampler has no fact-checker or external source; fluent form is not evidence of truth.")
    print("For real systems, hallucinations and output quality are not demonstrated here; evaluate the real model.")


if __name__ == "__main__":
    main()
