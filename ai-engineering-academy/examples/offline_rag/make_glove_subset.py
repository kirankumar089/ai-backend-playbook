"""
Provenance script (run once, by the course author; learners do NOT need to run it): cut the real GloVe word vectors down to the most
frequent 70,000 words so they fit in the repository.

Source: the Hugging Face repository `fse/glove-wiki-gigaword-50` (files glove-wiki-gigaword-50.model and ...model.vectors.npy). Its README says these are the
Stanford NLP Group's GloVe vectors for 400,000 English words, trained on Wikipedia 2014 and Gigaword 5 (6 billion tokens), uncased, 50 dimensions,
published under the Public Domain Dedication and License (the README's statement; Stanford's own page could not be read).

This script needs `gensim`, which is NOT in the course requirements (it is only used to read the original file format):
    python make_glove_subset.py <folder holding the two downloaded files>
Output (in examples/offline_rag/data/):
    glove50_70k.npy         (70000-or-fewer, 50) float16 array, the vectors of the kept words in frequency order
    glove50_70k_vocab.txt   one word per line, same order
float16 halves the file; load with .astype("float32") and expect cosine similarities to differ from the original in the 3rd decimal at most.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np

KEEP = 70000


def main(folder):
    from gensim.models import KeyedVectors

    folder = Path(folder)
    kv = KeyedVectors.load(str(folder / "glove-wiki-gigaword-50.model"), mmap="r")
    words, rows = [], []
    for i, w in enumerate(kv.index_to_key[:KEEP]):
        if w.isascii() and w.isprintable() and " " not in w:
            words.append(w)
            rows.append(i)
    mat = np.asarray(kv.vectors[rows], dtype=np.float32).astype(np.float16)
    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    np.save(out / "glove50_70k.npy", mat)
    (out / "glove50_70k_vocab.txt").write_text("\n".join(words) + "\n", encoding="ascii")
    print("kept words:", len(words), "dimensions:", mat.shape[1], "bytes:", mat.nbytes)
    for name in ("glove50_70k.npy", "glove50_70k_vocab.txt"):
        print(name, hashlib.sha256((out / name).read_bytes()).hexdigest()[:16])


if __name__ == "__main__":
    main(sys.argv[1])
