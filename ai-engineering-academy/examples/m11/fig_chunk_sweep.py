"""Figure: chunk-size sweep on the Meridian corpus (recall@3 per configuration).

Run from examples/m11:  python fig_chunk_sweep.py
Writes assets/img/m11/ingest_chunk_sweep.png using the shared m03 figure style.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "m03"))
sys.path.insert(0, str(HERE.parent))

import matplotlib.pyplot as plt  # noqa: E402
from figstyle import setup, save  # noqa: E402
from m11.ingest_lib import chunk_markdown_sections, chunk_sentences, chunk_tokens  # noqa: E402
from offline_rag.embedders import GloveAverageEmbedder  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402


def recall(chunks, questions, embedder, k=3):
    texts = [c.text for c in chunks]
    vectors = embedder.embed_many(texts)
    hits = answered = 0
    for q in questions:
        if not q["gold_docs"]:
            continue
        answered += 1
        v = embedder.embed(q["question"])
        top = sorted(range(len(chunks)), key=lambda i: (-float(vectors[i] @ v), i))[:k]
        got = {chunks[i].doc_id for i in top}
        hits += int(all(g in got for g in q["gold_docs"]))
    return hits / answered


def main():
    setup()
    docs = load_docs()
    questions = load_questions()
    tokenizer = Tokenizer.from_file(str(HERE.parent / "m09" / "data" / "gpt2_tokenizer.json"))
    embedder = GloveAverageEmbedder()

    rows = []
    for size in (100, 200, 400, 800):
        for frac in (0.0, 0.1, 0.25):
            overlap = int(size * frac)
            chunks = []
            for d in docs:
                chunks.extend(chunk_tokens(d["text"], d["doc_id"], tokenizer, size=size, overlap=overlap))
            rows.append((f"{size} tok, overlap {overlap}", len(chunks), recall(chunks, questions, embedder), "tokens"))
    sections = []
    for d in docs:
        sections.extend(chunk_markdown_sections(d["text"], d["doc_id"]))
    rows.append(("markdown sections", len(sections), recall(sections, questions, embedder), "other"))
    sentences = []
    for d in docs:
        sentences.extend(chunk_sentences(d["text"], d["doc_id"], max_chars=600))
    rows.append(("sentence groups (<=600 chars)", len(sentences), recall(sentences, questions, embedder), "other"))
    rows.sort(key=lambda r: r[2])  # lowest recall at the bottom of the chart

    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    names = [r[0] for r in rows]
    values = [r[2] for r in rows]
    colors = ["C0" if r[3] == "tokens" else "C1" for r in rows]
    bars = ax.barh(names, values, color=colors, height=0.62)
    for bar, r in zip(bars, rows):
        ax.text(bar.get_width() + 0.008, bar.get_y() + bar.get_height() / 2,
                f"{r[2]:.2f}  ({r[1]} chunks)", va="center", fontsize=9, color="0.15")
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("doc-level recall@3 over 56 answerable questions (GloVe-average stand-in)")
    ax.set_title("Chunking sweep on the 32-doc Meridian corpus: measure, do not guess")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="C0", label="fixed token windows"),
                       Patch(color="C1", label="structure-aware splits")], loc="upper center", bbox_to_anchor=(0.5, -0.14), ncols=2)
    fig.tight_layout()
    save(fig, "m11/ingest_chunk_sweep")
    print(f"wrote figure: best={rows[-1][0]} {rows[-1][2]:.3f}; worst={rows[0][0]} {rows[0][2]:.3f}")


if __name__ == "__main__":
    main()
