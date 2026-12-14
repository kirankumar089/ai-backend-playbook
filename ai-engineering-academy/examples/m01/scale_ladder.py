"""
Module 1 - AI, machine learning and deep learning are nested, and the thing that grows from one to the next is the model.

Every model is a list of numbers (parameters). This script counts them for four systems that solve versions of the same
task, and turns the count into memory. Standard library only.

Sources for the two real-world figures: GPT-3's 175 billion parameters is stated in its paper's abstract (Brown et al.,
arXiv 2005.14165, read 11 December 2026). The other three systems are ones we build ourselves in this course.
"""
from rule_vs_learned import KEYWORDS, load, split, train


def mlp_params(layers):
    """A fully connected network: each layer has (inputs x outputs) weights and one bias per output."""
    return sum(a * b + b for a, b in zip(layers, layers[1:]))


def human(n):
    for unit, size in (("billion", 1e9), ("million", 1e6)):
        if n >= size:
            return f"{n / size:g} {unit}"
    return f"{n:,}"


def main():
    weights, bias = train(split(load())[0])
    vocab = len(weights)
    ladder = [
        ("hand-written rule (AI, not machine learning)", len(KEYWORDS), "a person chose these five words"),
        ("counting model from Lesson 1 (machine learning)", vocab + 1, "found by counting; one number per word plus a bias"),
        ("small neural network (deep learning)", mlp_params([vocab, 16, 1]), f"{vocab} inputs -> 16 hidden units -> 1 output"),
        ("GPT-3 (deep learning, large language model)", 175_000_000_000, "stated in the GPT-3 paper's abstract"),
    ]
    print(f"{'system':<50}{'parameters':>16}{'fp16 memory':>16}   how the count arises")
    for name, n, how in ladder:
        gb = n * 2 / 1e9
        mem = f"{gb:,.0f} GB" if gb >= 1 else (f"{gb * 1000:,.1f} MB" if gb >= 0.001 else f"{n * 2:,} bytes")
        print(f"{name:<50}{human(n):>16}{mem:>16}   {how}")
    ratio = ladder[3][1] / ladder[1][1]
    print(f"\nGPT-3 has about {ratio / 1e9:.1f} billion times as many parameters as our counting model.")
    print(f"Check the small network by hand: {vocab}*16 + 16 (hidden layer) + 16*1 + 1 (output layer) = {vocab * 16 + 16 + 16 + 1}")


if __name__ == "__main__":
    main()
