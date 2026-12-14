"""Milestone 2 check: embed consistently, verify unit length, stability and the zero-vector trap."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions
emb = GloveAverageEmbedder()
docs = load_docs()
matrix = np.array(emb.embed_many([d["text"] for d in docs]))

# 1. Every vector is dim 50 and unit length, so dot product == cosine.
assert matrix.shape == (32, 50)
assert np.allclose(np.linalg.norm(matrix, axis=1), 1.0, atol=1e-6)
print(f"stored {matrix.shape[0]} doc vectors, dim {matrix.shape[1]}, norms ~1.0")

# 2. Same text twice -> the same vector (the stored matrix must be reproducible).
assert np.array_equal(emb.embed(docs[0]["text"]), matrix[0])
print("re-embedding doc 0 reproduces the stored vector exactly")

# 3. A query made only of words the 69,609-word vocabulary lacks -> zero vector.
q = emb.embed("saml kvth plmzx")
assert np.linalg.norm(q) == 0.0
assert np.all(matrix @ q == 0.0)
print(f"OOV query norm 0.0 -> all {len(matrix)} dot scores 0.0; ranking is a tie, order arbitrary")

# 4. Real q49 loses 'saml', its one distinctive word: coverage drops, retrieval degrades.
q49 = next(q["question"] for q in load_questions() if q["id"] == "q49")
assert "saml" not in emb.words_used(q49)
print(f"q49 used words: {emb.words_used(q49)}; 'saml' has no GloVe vector")
