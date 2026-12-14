"""Reference solution: the smallest k that rescues the q19 retrieval miss, and the q42 conflict gap."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions


def main():
    root = Path(__file__).resolve().parents[3]
    docs = load_docs(root)
    questions = {q["id"]: q for q in load_questions(root)}
    embedder = GloveAverageEmbedder()
    chunks = [" ".join(d["text"].split()) for d in docs]
    matrix = embedder.embed_many(chunks)

    q19 = questions["q19"]
    scores = matrix @ embedder.embed(q19["question"])
    order = np.argsort(scores)[::-1]
    gold = q19["gold_docs"][0]
    gold_index = next(i for i, d in enumerate(docs) if d["doc_id"] == gold)
    rank = int(np.where(order == gold_index)[0][0])  # 0-based rank of the gold doc
    print(f"q19: {q19['question']}")
    print(f"  top-3: {[(docs[int(j)]['doc_id'], round(float(scores[int(j)]), 3)) for j in order[:3]]}")
    print(f"  gold {gold} score={float(scores[gold_index]):.3f}; rank={rank + 1}; smallest rescuing k={rank + 1}")
    print(f"  hand check: third place {float(scores[int(order[2])]):.3f} - gold {float(scores[gold_index]):.3f} = {float(scores[int(order[2])]) - float(scores[gold_index]):.3f}")

    q42 = questions["q42"]
    scores = matrix @ embedder.embed(q42["question"])
    order = np.argsort(scores)[::-1][:2]
    pair = [(docs[int(j)]["doc_id"], float(scores[int(j)]), docs[int(j)]["last_updated"]) for j in order]
    print(f"q42: {q42['question']}")
    print(f"  winner on score: {pair[0][0]} ({pair[0][1]:.3f}, last_updated {pair[0][2]})")
    print(f"  runner-up on score: {pair[1][0]} ({pair[1][1]:.3f}, last_updated {pair[1][2]})")
    print(f"  score gap: {pair[0][1] - pair[1][1]:.3f}; the later last_updated is {max(p[2] for p in pair)}")
    print("  similarity ranks the archived doc first; only last_updated resolves the policy")


if __name__ == "__main__":
    main()
