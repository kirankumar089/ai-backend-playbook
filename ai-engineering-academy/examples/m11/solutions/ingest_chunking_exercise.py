"""Exercise solution: ingestion and chunking (Module 11, author rag2)."""
from pathlib import Path
import sys
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `m11` and `offline_rag` import
from m11.ingest_lib import chunk_characters, chunk_tokens, chunk_sentences

DOC = ("Refunds are available within 30 calendar days of purchase. Password resets are handled from the "
       "account page. Invoices can be downloaded from the billing page at any time.")


def main():
    # 1) fixed characters, overlap 0 vs 25%
    zero = chunk_characters(DOC, "doc", 40, overlap=0)
    quarter = chunk_characters(DOC, "doc", 40, overlap=10)
    print(f"fixed chars  size=40 overlap=0  -> {len(zero)} chunks; offsets={[(c.char_start, c.char_end) for c in zero]}")
    print(f"fixed chars  size=40 overlap=10 -> {len(quarter)} chunks; overlap 25% of size")
    # 2) fixed tokens: GPT-2 tokenizer (local file, not a provider tokenizer)
    tokenizer = Tokenizer.from_file(str(HERE.parent.parent / "m09" / "data" / "gpt2_tokenizer.json"))
    print(f"whole doc GPT-2 tokens: {len(tokenizer.encode(DOC).ids)}")
    for size in (10, 25):
        chunks = chunk_tokens(DOC, "doc", tokenizer, size=size, overlap=max(1, size // 4))
        print(f"fixed tokens size={size} overlap={max(1, size // 4)} -> {len(chunks)} chunks")
    # 3) sentence grouping (the library groups sentences up to a max_chars budget; 171-char doc fits one)
    sentences = chunk_sentences(DOC, "doc")
    print(f"sentence chunks at default budget: {len(sentences)}")
    for chunk in chunk_sentences(DOC, "doc", max_chars=100):
        print(f"  [{chunk.char_start}:{chunk.char_end}] {chunk.text}")
    # 4) straddling sentence under fixed characters
    target = "30 calendar days"
    fixed = chunk_characters(DOC, "doc", 40, overlap=0)
    print(f"question 4: target phrase '{target}' starts at char {DOC.find(target)}")
    print(f"  fixed-40/overlap-0 chunks that contain the whole phrase: {sum(target in c.text for c in fixed)}")
    print(f"  a size-40 window starting at 0 ends at 40; phrase spans chars {DOC.find(target)}-{DOC.find(target)+len(target)}")
    overlap_fix = chunk_characters(DOC, "doc", 40, overlap=12)
    print(f"  with overlap 12, chunks containing the phrase: {sum(target in c.text for c in overlap_fix)}")
    # 5) hand arithmetic printed for the size=40 case
    total = len(DOC)
    import math
    print(f"hand check: len(DOC)={total}; ceil({total}/40)={math.ceil(total/40)} chunks with no overlap (code says {len(zero)}); "
          f"stride=40-10=30 -> about ceil(({total}-40)/30)+1={math.ceil((total-40)/30)+1} chunks with overlap 10 (code says {len(quarter)}).")


if __name__ == "__main__":
    main()
