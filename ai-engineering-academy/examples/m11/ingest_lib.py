"""Small offline ingestion primitives used by Module 11 lessons.

These helpers intentionally keep source offsets and page/heading metadata. They
are teaching code, not a robust general-purpose PDF parsing system.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from collections import Counter

from pypdf import PdfReader


@dataclass(frozen=True)
class Chunk:
    """One searchable text span with source metadata for later citations."""
    doc_id: str
    chunk_id: str
    text: str
    page: int | None
    heading: str | None
    char_start: int
    char_end: int


def extract_pdf(path: str | Path) -> list[dict]:
    """Extract page text with pypdf; reject a PDF whose pages have no text layer."""
    path = Path(path)
    reader = PdfReader(str(path))
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        pages.append({"page": number, "text": page.extract_text() or ""})
    if not any(item["text"].strip() for item in pages):
        raise ValueError(f"no extractable text in {path.name}; OCR not run here")
    return pages


def clean_pages(pages: list[dict], repeat_fraction: float = 0.5) -> tuple[list[dict], dict]:
    """Remove frequent exact lines, repair line-end hyphenation, normalize whitespace."""
    lines_by_page = [p["text"].splitlines() for p in pages]
    counts = Counter(line.strip() for lines in lines_by_page for line in lines if line.strip())
    threshold = max(2, int(len(pages) * repeat_fraction + 0.999))
    repeated = {line for line, count in counts.items() if count >= threshold and len(line) < 100}
    out = []
    before = after = 0
    for page, lines in zip(pages, lines_by_page):
        raw = "\n".join(lines)
        before += len(raw)
        kept = [line for line in lines if line.strip() not in repeated]
        text = "\n".join(kept)
        text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{2,}", "\n", text).strip()
        after += len(text)
        out.append({**page, "text": text})
    return out, {"chars_before": before, "chars_after": after, "removed_chars": before - after,
                 "repeated_lines_removed": sorted(repeated)}


def _char_spans(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("require size > overlap >= 0")
    spans = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        spans.append((start, end))
        if end == len(text):
            break
        start = end - overlap
    return spans


def chunk_characters(text: str, doc_id: str, size: int, overlap: int = 0,
                     page: int | None = None, heading: str | None = None,
                     prefix: str = "c") -> list[Chunk]:
    """Split a string into fixed-character spans, retaining exact source offsets."""
    return [Chunk(doc_id, f"{prefix}{i:04d}", text[a:b], page, heading, a, b)
            for i, (a, b) in enumerate(_char_spans(text, size, overlap))]


def chunk_tokens(text: str, doc_id: str, tokenizer, size: int, overlap: int = 0,
                 page: int | None = None, heading: str | None = None,
                 prefix: str = "t") -> list[Chunk]:
    """Split on GPT-2 tokenizer offsets; tokenizer file is local and not provider-specific."""
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("require size > overlap >= 0")
    encoding = tokenizer.encode(text)
    offsets = [(a, b) for a, b in encoding.offsets if b > a]
    chunks, start, i = [], 0, 0
    while start < len(offsets):
        end_i = min(len(offsets), start + size)
        a, b = offsets[start][0], offsets[end_i - 1][1]
        chunks.append(Chunk(doc_id, f"{prefix}{i:04d}", text[a:b], page, heading, a, b))
        if end_i == len(offsets):
            break
        start = end_i - overlap
        i += 1
    return chunks


def chunk_sentences(text: str, doc_id: str, max_chars: int = 450) -> list[Chunk]:
    """A small punctuation-based sentence grouper; abbreviations are a known limit."""
    matches = list(re.finditer(r"[^.!?]+(?:[.!?]+|$)", text, re.S))
    chunks, group, start = [], "", None
    for match in matches:
        sentence = match.group().strip()
        if not sentence:
            continue
        if group and len(group) + len(sentence) + 1 > max_chars:
            chunks.append(Chunk(doc_id, f"s{len(chunks):04d}", group, None, None, start, start + len(group)))
            group, start = "", None
        if start is None:
            start = match.start() + len(match.group()) - len(match.group().lstrip())
        group = f"{group} {sentence}".strip()
    if group:
        chunks.append(Chunk(doc_id, f"s{len(chunks):04d}", group, None, None, start, start + len(group)))
    return chunks


def chunk_markdown_sections(text: str, doc_id: str) -> list[Chunk]:
    """Split Markdown at headings while retaining each section's heading label."""
    matches = list(re.finditer(r"(?m)^#{1,6} .+$", text))
    if not matches:
        return chunk_characters(text, doc_id, max(1, len(text)), prefix="h")
    chunks = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        heading = match.group().lstrip("# ").strip()
        body = text[match.start():end].strip()
        chunks.append(Chunk(doc_id, f"h{i:04d}", body, None, heading, match.start(), end))
    return chunks


def recursive_split(text: str, doc_id: str, size: int = 450, overlap: int = 40) -> list[Chunk]:
    """Prefer paragraph, then sentence, then character boundaries under a size cap."""
    if size <= overlap or overlap < 0:
        raise ValueError("require size > overlap >= 0")
    pieces = []
    for paragraph_match in re.finditer(r"\S(?:.*?\S)?(?=\n\s*\n|\Z)", text, re.S):
        a, b = paragraph_match.span()
        paragraph = text[a:b]
        if len(paragraph) <= size:
            pieces.append((a, b, paragraph))
        else:
            for sent in re.finditer(r"[^.!?]+(?:[.!?]+|$)", paragraph, re.S):
                sa, sb = a + sent.start(), a + sent.end()
                sentence = text[sa:sb].strip()
                if len(sentence) <= size:
                    pieces.append((sa, sb, sentence))
                else:
                    pieces.extend((x + sa, y + sa, text[x + sa:y + sa]) for x, y in _char_spans(sentence, size, 0))
    merged = []
    for a, b, piece in pieces:
        if merged and len(merged[-1][2]) + len(piece) + 1 <= size:
            old_a, _, old = merged[-1]
            merged[-1] = (old_a, b, old + " " + piece)
        else:
            merged.append((a, b, piece))
    chunks = []
    for i, (a, b, piece) in enumerate(merged):
        if chunks and overlap:
            prior = chunks[-1]
            tail = prior.text[-overlap:]
            piece = tail + piece
            a = max(0, a - len(tail))
        chunks.append(Chunk(doc_id, f"r{i:04d}", piece, None, None, a, b))
    return chunks
