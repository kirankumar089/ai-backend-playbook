"""
embedders: a small, REAL text embedder that runs offline, for the retrieval lessons.  (Coordinator-owned: lessons import it, they do not edit it.)

What it is
    GloveAverageEmbedder turns a piece of text into a vector of 50 numbers. It uses real pretrained GloVe word vectors (Stanford NLP Group; the
    70,000 most frequent English words, 50 dimensions, stored in data/glove50_70k.npy; provenance and licence are in make_glove_subset.py).
    The vector for a text is the AVERAGE of the vectors of its words, optionally weighted so that rare words count for more, then scaled to length 1.

What it is NOT  (say this in every lesson that uses it)
    * It is not what production RAG systems use. They use neural sentence-embedding models that read the whole sentence in context. This stand-in
      is a "bag of word vectors": word ORDER is thrown away ("dog bites man" and "man bites dog" get the same vector), a word has ONE vector
      whatever it means in the sentence ("bank" the river and "bank" the building), and a word that is not in the 70,000-word vocabulary is
      ignored (see `coverage`). Its job is to let you SEE what an embedding is and what similarity search does, on a laptop, with no download.
    * Its similarity scores are not comparable with any real model's scores. Never quote one as if it were.

Everything here is deterministic. Vectors are float32 and unit length, so the dot product of two vectors IS their cosine similarity.
"""
import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data"
WORD_RE = re.compile(r"[a-z0-9]+")


def tokenize(text):
    """Lowercase and keep runs of letters and digits: 'Get my money back!' -> ['get', 'my', 'money', 'back']."""
    return WORD_RE.findall(text.lower())


@lru_cache(maxsize=1)
def _load():
    vocab = (DATA / "glove50_70k_vocab.txt").read_text(encoding="ascii").split("\n")
    vocab = [w for w in vocab if w]
    mat = np.load(DATA / "glove50_70k.npy").astype(np.float32)
    index = {w: i for i, w in enumerate(vocab)}
    return vocab, mat, index


def word_vector(word):
    """The 50-number GloVe vector of one word (as stored), or None if the word is not in the 70,000-word vocabulary."""
    _, mat, index = _load()
    i = index.get(word.lower())
    return None if i is None else mat[i]


def vocabulary_size():
    return len(_load()[0])


def unit(v):
    n = float(np.linalg.norm(v))
    return v if n == 0.0 else (v / n).astype(np.float32)


def cosine(a, b):
    """Cosine similarity of two vectors of any length (the dot product after scaling both to length 1)."""
    return float(np.dot(unit(np.asarray(a, dtype=np.float32)), unit(np.asarray(b, dtype=np.float32))))


class GloveAverageEmbedder:
    """embed(text) -> unit vector of 50 floats.

    stop_words: words to ignore (they carry little meaning and would dominate an average); pass None for the built-in short list, or () to keep all.
    idf:        optional dict word -> weight (for example from the corpus you are searching); words missing from it get `default_idf`.
                With idf=None every kept word counts equally.
    """

    dim = 50

    STOP = frozenset("a an the and or but if of to in on at by for with from as is are was were be been it its this that these those i you he she we they my your our their me us them do does did can could will would should may might not no so than then there here what which who whom how when where why about into over under up down out off again also just very".split())

    def __init__(self, stop_words=None, idf=None, default_idf=1.0):
        self.stop = self.STOP if stop_words is None else frozenset(stop_words)
        self.idf = idf
        self.default_idf = default_idf

    def words_used(self, text):
        """The words of `text` that actually contribute: not a stop word, and present in the vocabulary."""
        return [w for w in tokenize(text) if w not in self.stop and word_vector(w) is not None]

    def coverage(self, text):
        """(words that contributed, content words in the text). The difference is the words this embedder cannot see."""
        content = [w for w in tokenize(text) if w not in self.stop]
        return len(self.words_used(text)), len(content)

    def embed(self, text):
        acc = np.zeros(self.dim, dtype=np.float32)
        total = 0.0
        for w in self.words_used(text):
            weight = self.default_idf if self.idf is None else self.idf.get(w, self.default_idf)
            acc += weight * unit(word_vector(w))
            total += weight
        if total == 0.0:
            return acc  # all zeros: nothing in the text is known to this embedder; its similarity to everything is 0
        return unit(acc / total)

    def embed_many(self, texts):
        return np.vstack([self.embed(t) for t in texts]).astype(np.float32)


def idf_from_corpus(texts, stop_words=None):
    """A simple inverse document frequency table: idf(w) = ln((1 + N) / (1 + df(w))) + 1, where df is the number of texts containing w.
    Rare words get larger weights. (m08/bow-tfidf-ngrams teaches this idea properly; here it is only a weighting for the average.)"""
    stop = GloveAverageEmbedder.STOP if stop_words is None else frozenset(stop_words)
    df = {}
    for t in texts:
        for w in set(tokenize(t)) - stop:
            df[w] = df.get(w, 0) + 1
    n = len(texts)
    return {w: math.log((1 + n) / (1 + c)) + 1.0 for w, c in df.items()}
