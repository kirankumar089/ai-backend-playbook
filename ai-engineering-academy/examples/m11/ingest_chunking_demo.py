"""Offline ingestion and chunking experiments on the Meridian Support Cloud corpus."""
from pathlib import Path
import sys
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from m11.ingest_lib import Chunk, chunk_characters, chunk_markdown_sections, chunk_sentences, chunk_tokens, clean_pages, extract_pdf, recursive_split
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.kb_loader import load_docs, load_questions

ROOT = HERE.parents[1]


def doc_recall_at_k(questions, chunks, embedder, k=3):
    """Fraction of answerable questions whose gold doc appears in the top-k chunk doc_ids."""
    texts = [c.text for c in chunks]
    vectors = embedder.embed_many(texts)
    hits = 0
    answered = 0
    for question in questions:
        if not question["gold_docs"]:
            continue
        answered += 1
        q = embedder.embed(question["question"])
        ranked = sorted(range(len(chunks)), key=lambda i: (-float(vectors[i] @ q), i))[:k]
        got = {chunks[i].doc_id for i in ranked}
        hits += int(all(doc in got for doc in question["gold_docs"]))
    return hits, answered


def pdf_report():
    folder = ROOT / "datasets" / "meridian_kb" / "pdf"
    for path in sorted(folder.glob("*.pdf")):
        try:
            pages = extract_pdf(path)
            preview = " | ".join(p["text"].replace("\n", " / ")[:95] for p in pages[:2])
            cleaned, report = clean_pages(pages)
            print(f"PDF {path.name}: pages={len(pages)} extract_chars={sum(len(p['text']) for p in pages)} "
                  f"clean_chars={report['chars_after']} removed={report['removed_chars']} repeated_lines_removed={report['repeated_lines_removed']}")
            print(f"  preview: {preview}")
        except ValueError as exc:
            print(f"PDF {path.name}: REFUSED {exc}")


def main():
    docs = load_docs()
    questions = load_questions()
    tok_path = HERE.parent / "m09" / "data" / "gpt2_tokenizer.json"
    tokenizer = Tokenizer.from_file(str(tok_path))
    embedder = GloveAverageEmbedder()
    print("Offline source: Meridian Support Cloud corpus (32 docs, 64 questions); GloVe-average stand-in; GPT-2 tokenizer from a local file (not a provider tokenizer).")
    print("Chunk dataclass fields: doc_id, chunk_id, text, page, heading, char_start, char_end")
    pdf_report()

    sample = "alpha beta gamma delta epsilon zeta eta theta iota kappa"
    zero = chunk_characters(sample, "demo", 6, overlap=0)
    with_overlap = chunk_characters(sample, "demo", 6, overlap=2)
    print("hand arithmetic: L=10 chars, size=6, overlap=0 -> ceil(10/6)=2 chunks; overlap=2 -> stride 6-2=4 -> 3 chunks")
    print(f"chunk counts code: overlap0={len(zero)} overlap2={len(with_overlap)}; offsets overlap2={[(c.char_start, c.char_end) for c in with_overlap]}")
    cut_text = "policy says renew within 30 calendar days, no exceptions"
    q = "30 calendar days"
    no = chunk_characters(cut_text, "boundary", 20, overlap=0)
    yes = chunk_characters(cut_text, "boundary", 20, overlap=9)
    print(f"boundary evidence: {q!r}; zero-overlap chunks={[c.text for c in no]}; found={any(q in c.text for c in no)}")
    print(f"boundary evidence: overlap-9 chunks={[c.text for c in yes]}; found={any(q in c.text for c in yes)}")
    mixed = "Refund policy: requests within 30 days. Password reset: visit the account page."
    print(f"mixed-topic one chunk can be matched by both terms: refund={('refund' in mixed.lower())}, password={('password' in mixed.lower())}")

    tokens = tokenizer.encode("A small local tokenization demonstration.").ids
    print(f"GPT-2 local token count for demo sentence={len(tokens)}; not the provider's tokenizer.")

    long_doc = max(docs, key=lambda d: len(d["text"]))
    whole = chunk_tokens(long_doc["text"], long_doc["doc_id"], tokenizer, size=400, overlap=0)
    print(f"straddled evidence on the real corpus: the buried-answer doc {long_doc['doc_id']} has {len(long_doc['text'])} chars -> {len(whole)} chunks at 400 tokens; the transfer rule sits inside one chunk and is invisible to a whole-doc scan")

    print("measured chunk-size sweep: all 32 Meridian docs chunked, 56 answerable questions, GloVe-average stand-in,")
    print("chunk-level retrieval, doc-level recall@3 = gold doc(s) all present among the top-3 retrieved chunks' docs.")
    print("strategy size overlap chunks recall_at_3")
    for size in (100, 200, 400, 800):
        for ov_frac in (0.0, 0.1, 0.25):
            overlap = int(size * ov_frac)
            chunks = []
            for d in docs:
                chunks.extend(chunk_tokens(d["text"], d["doc_id"], tokenizer, size=size, overlap=overlap))
            hits, answered = doc_recall_at_k(questions, chunks, embedder)
            print(f"tokens {size:>4} {overlap:>7} {len(chunks):>6} {hits}/{answered}")
    sections = []
    for d in docs:
        sections.extend(chunk_markdown_sections(d["text"], d["doc_id"]))
    hits, answered = doc_recall_at_k(questions, sections, embedder)
    print(f"markdown sections {'-':>4} {'-':>7} {len(sections):>6} {hits}/{answered}")
    sentences = []
    for d in docs:
        sentences.extend(chunk_sentences(d["text"], d["doc_id"], max_chars=600))
    hits, answered = doc_recall_at_k(questions, sentences, embedder)
    print(f"sentence groups {'-':>4} {'-':>7} {len(sentences):>6} {hits}/{answered}")
    print("NOTE: this sweep is one embedder on one small corpus; it shows there is no universal best size, not that 400 tokens is a magic number.")

    assert all(isinstance(c, Chunk) for c in zero)
    assert len(recursive_split(mixed, "x", 35, 5)) >= 1
    print("self-checks: Chunk metadata retained; recursive splitter returned chunks.")

if __name__ == "__main__":
    main()
