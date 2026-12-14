"""
m09 - Algorithm 1 of the BPE paper, run as printed.

Sennrich, Haddow and Birch (2015), "Neural Machine Translation of Rare Words with Subword Units", arXiv 1508.07909, Algorithm 1
("Learn BPE operations"). The code below is that listing, transcribed with only the formatting changed (indentation, a main guard).
We run it on the dictionary that the listing itself contains, and print the first merges. The paper's Figure 1 prints merges for a
DIFFERENT dictionary ({'low', 'lowest', 'newer', 'wider'}), so the listing's output and the figure's text are not the same list.
"""
import collections
import re


def get_stats(vocab):
    pairs = collections.defaultdict(int)
    for word, freq in vocab.items():
        symbols = word.split()
        for i in range(len(symbols) - 1):
            pairs[symbols[i], symbols[i + 1]] += freq
    return pairs


def merge_vocab(pair, v_in):
    v_out = {}
    bigram = re.escape(" ".join(pair))
    p = re.compile(r"(?<!\S)" + bigram + r"(?!\S)")
    for word in v_in:
        w_out = p.sub("".join(pair), word)
        v_out[w_out] = v_in[word]
    return v_out


def main():
    vocab = {"l o w </w>": 5, "l o w e r </w>": 2, "n e w e s t </w>": 6, "w i d e s t </w>": 3}
    num_merges = 10
    print("Algorithm 1 as printed, on its own dictionary: the first merges are")
    for i in range(num_merges):
        pairs = get_stats(vocab)
        best = max(pairs, key=pairs.get)
        vocab = merge_vocab(best, vocab)
        print(f"  {i + 1:>2}. {best[0]} + {best[1]}  ->  {best[0] + best[1]}")
    print("final vocabulary:", list(vocab))


if __name__ == "__main__":
    main()
