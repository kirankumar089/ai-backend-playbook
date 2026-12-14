"""
tokenizer_bpe: byte-pair encoding from scratch.

Language models do not read words or letters. They read TOKENS: pieces of text chosen so that common strings are one piece and rare
strings are several. Byte-pair encoding (BPE) is the usual way to choose them. The recipe, as adapted for text in Sennrich, Haddow and
Birch (2015, arXiv 1508.07909, Algorithm 1): start with every word split into characters plus an end-of-word marker, then repeat
"find the most frequent adjacent pair of symbols and merge it into one new symbol" a fixed number of times. The merges you learned,
in order, ARE the tokenizer. Standard library only.
"""
import re
from collections import Counter

END_OF_WORD = "</w>"


def word_frequencies(texts):
    c = Counter()
    for t in texts:
        for w in re.findall(r"[a-z0-9']+|[^\sa-z0-9']", t.lower()):
            c[w] += 1
    return c


def to_symbols(word):
    return tuple(word) + (END_OF_WORD,)


def pair_counts(vocab):
    pairs = Counter()
    for symbols, freq in vocab.items():
        for a, b in zip(symbols, symbols[1:]):
            pairs[(a, b)] += freq
    return pairs


def merge_pair(vocab, pair):
    merged = {}
    for symbols, freq in vocab.items():
        out, i = [], 0
        while i < len(symbols):
            if i < len(symbols) - 1 and (symbols[i], symbols[i + 1]) == pair:
                out.append(symbols[i] + symbols[i + 1])
                i += 2
            else:
                out.append(symbols[i])
                i += 1
        merged[tuple(out)] = freq
    return merged


def learn_bpe(word_freq, num_merges):
    """Return the list of merges, in the order learned. A tie goes to the pair counted first (dicts keep insertion order), exactly the rule of Algorithm 1 in the paper,
    so the same text always gives the same merges."""
    vocab = {to_symbols(w): f for w, f in word_freq.items()}
    merges = []
    for _ in range(num_merges):
        pairs = pair_counts(vocab)
        if not pairs:
            break
        best = max(pairs, key=pairs.get)                    # most frequent; a tie goes to the pair seen FIRST, as in the paper's Algorithm 1
        merges.append(best)
        vocab = merge_pair(vocab, best)
    return merges, vocab


def encode_word(word, merges):
    """Apply the learned merges, in order, to a word the tokenizer may never have seen."""
    symbols = to_symbols(word)
    for pair in merges:
        out, i = [], 0
        while i < len(symbols):
            if i < len(symbols) - 1 and (symbols[i], symbols[i + 1]) == pair:
                out.append(symbols[i] + symbols[i + 1])
                i += 2
            else:
                out.append(symbols[i])
                i += 1
        symbols = tuple(out)
    return list(symbols)
