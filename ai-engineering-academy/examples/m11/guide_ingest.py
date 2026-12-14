"""Milestone 1 check: extract, clean, refuse the scanned PDF, chunk with metadata."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from m11.ingest_lib import Chunk, clean_pages, extract_pdf, recursive_split
from offline_rag.kb_loader import academy_root, load_docs

pdfs = academy_root() / "datasets" / "meridian_kb" / "pdf"

# 1. The scanned PDF is refused: no text layer, so OCR is required and is not run here.
try:
    extract_pdf(pdfs / "scanned_notice.pdf")
    raise AssertionError("scanned PDF must raise ValueError")
except ValueError as exc:
    print(f"scanned refused: {exc}")

# 2. Extraction + cleaning on the messy runbook: repeated boilerplate is removed.
pages = extract_pdf(pdfs / "messy_runbook.pdf")
cleaned, report = clean_pages(pages)
assert len(pages) == 4 and report["removed_chars"] == 878
print(f"messy_runbook: pages={len(pages)} extract={sum(len(p['text']) for p in pages)} removed={report['removed_chars']}")

# 3. Chunking keeps metadata: 450-char recursive split on the buried-transfer-rule doc.
doc = next(d for d in load_docs() if d["doc_id"] == "MKB-030")
chunks = recursive_split(doc["text"], doc["doc_id"], size=450, overlap=40)
assert all(c.doc_id == "MKB-030" and c.text and c.char_end > c.char_start for c in chunks)
first = chunks[0]
assert isinstance(first, Chunk) and first.chunk_id == "r0000" and first.heading is None
print(f"MKB-030: {len(doc['text'])} chars -> {len(chunks)} chunks; first '{first.chunk_id}' chars {first.char_start}-{first.char_end}")
