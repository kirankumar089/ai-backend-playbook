"""Review exercise 1: chunk one KB document and verify the metadata that citations need later."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from m11.ingest_lib import chunk_characters
from offline_rag.kb_loader import load_docs

doc = next(d for d in load_docs() if d["doc_id"] == "MKB-001")
chunks = chunk_characters(doc["text"], doc["doc_id"], size=200, overlap=40)
first, second = chunks[0], chunks[1]

# 1. Every chunk knows its source: doc, chunk id, and the character span inside the document.
assert all(c.doc_id == "MKB-001" and c.chunk_id and c.text for c in chunks)
assert (first.char_start, first.char_end) == (0, 200)
# 2. Overlap-40 means consecutive chunks share 40 characters: stride is size - overlap.
assert second.char_start == first.char_end - 40
assert first.text[-40:] == second.text[:40]
# 3. No characters are lost: the last chunk reaches the end of the document.
assert chunks[-1].char_end == len(doc["text"])
print(f"MKB-001: {len(doc['text'])} chars -> {len(chunks)} chunks at size 200, overlap 40")
print(f"chunk 1: chars {first.char_start}-{first.char_end}; chunk 2 starts at {second.char_start} (stride 160)")
