"""
toylm: a language model small enough to read.

A language model assigns a probability to every possible NEXT token given the text so far. This one uses only the previous token (a
"bigram" model), counts how often each token followed each other token in the synthetic support tickets, and turns the counts into
probabilities. A real model computes those probabilities with a neural network that looks at thousands of previous tokens; the loop
around it (turn text into tokens, get next-token probabilities, pick one, append it, repeat until a stop token) is the same.

Standard library only. Data: datasets/tickets_synthetic.csv (SYNTHETIC tickets; nothing here is learned from real text).
"""
import csv
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START, END = "<start>", "<end>"


def load_texts(path=None):
    path = path or ROOT / "datasets" / "tickets_synthetic.csv"
    with open(path, encoding="utf-8", newline="") as f:
        return [r["text"] for r in csv.DictReader(f)]


def tokenize(text):
    """Split into word tokens. A real tokenizer splits into SUBWORDS (see tokenizer_bpe.py); words keep this model readable."""
    return text.lower().replace(",", " ,").replace(":", " :").split()


class ToyLM:
    def __init__(self, texts):
        self.counts = defaultdict(Counter)
        for t in texts:
            toks = [START] + tokenize(t) + [END]
            for a, b in zip(toks, toks[1:]):
                self.counts[a][b] += 1
        self.vocab = sorted({w for c in self.counts.values() for w in c} | set(self.counts))

    def next_probs(self, prev):
        """The model's output: a probability for every token that ever followed `prev`. They sum to 1."""
        c = self.counts[prev]
        total = sum(c.values())
        return {w: n / total for w, n in c.items()}

    # ---- the three knobs a real API exposes -------------------------------------------------------------------------
    @staticmethod
    def apply_temperature(probs, temperature):
        """Rescale probabilities. temperature < 1 sharpens (the likeliest token gets likelier), > 1 flattens. 0 means 'always the likeliest'."""
        if temperature <= 0:
            best = max(probs, key=probs.get)
            return {w: (1.0 if w == best else 0.0) for w in probs}
        logits = {w: math.log(p) / temperature for w, p in probs.items()}
        m = max(logits.values())
        exp = {w: math.exp(v - m) for w, v in logits.items()}
        z = sum(exp.values())
        return {w: v / z for w, v in exp.items()}

    @staticmethod
    def top_k(probs, k):
        """Keep only the k likeliest tokens, then renormalise so they sum to 1 again."""
        keep = dict(sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))[:k])
        z = sum(keep.values())
        return {w: p / z for w, p in keep.items()}

    @staticmethod
    def top_p(probs, p):
        """Keep the smallest set of likeliest tokens whose probabilities add up to at least p ('nucleus' sampling), then renormalise."""
        keep, total = {}, 0.0
        for w, pr in sorted(probs.items(), key=lambda kv: (-kv[1], kv[0])):
            keep[w] = pr
            total += pr
            if total >= p:
                break
        z = sum(keep.values())
        return {w: pr / z for w, pr in keep.items()}

    def generate(self, rng, prompt="", temperature=1.0, top_k=None, top_p=None, max_tokens=20, trace=None):
        """Generate one token at a time. `trace`, if a list, receives (previous token, distribution actually sampled from, chosen token)."""
        toks = [START] + tokenize(prompt)
        out = []
        for _ in range(max_tokens):
            probs = self.next_probs(toks[-1]) if toks[-1] in self.counts else self.next_probs(START)
            probs = self.apply_temperature(probs, temperature)
            if top_k:
                probs = self.top_k(probs, top_k)
            if top_p:
                probs = self.top_p(probs, top_p)
            words = sorted(probs)
            choice = rng.choices(words, weights=[probs[w] for w in words])[0]
            if trace is not None:
                trace.append((toks[-1], dict(probs), choice))
            if choice == END:
                break
            toks.append(choice)
            out.append(choice)
        return " ".join(out)


def entropy_bits(probs):
    """How uncertain the model is about the next token, in bits: 0 = certain, log2(n) = n equally likely options."""
    return -sum(p * math.log2(p) for p in probs.values() if p > 0)


def make_model():
    return ToyLM(load_texts())
