"""Small standard-library loader for the synthetic Meridian knowledge base."""
from __future__ import annotations

import json
from pathlib import Path


def academy_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _parse_doc(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise ValueError(f"Missing metadata header: {path}")
    _, header, body = raw.split("---\n", 2)
    fields = {}
    for line in header.splitlines():
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError(f"Invalid metadata line in {path}: {line}")
        fields[key.strip()] = value.strip()
    required = ("title", "doc_id", "version", "last_updated", "owner_team")
    missing = [name for name in required if not fields.get(name)]
    if missing:
        raise ValueError(f"Missing metadata fields in {path}: {', '.join(missing)}")
    return {
        "doc_id": fields["doc_id"],
        "title": fields["title"],
        "version": fields["version"],
        "last_updated": fields["last_updated"],
        "owner": fields["owner_team"],
        "text": body.strip(),
        "path": str(path.resolve()),
    }


def load_docs(root: Path | str | None = None) -> list[dict]:
    """Load sorted document records, excluding the nested PDF directory."""
    base = Path(root).resolve() if root is not None else academy_root()
    docs_dir = base / "datasets" / "meridian_kb"
    return [_parse_doc(path) for path in sorted(docs_dir.glob("MKB-*.md"))]


def load_questions(root: Path | str | None = None) -> list[dict]:
    """Load the deterministic evaluation-question list."""
    base = Path(root).resolve() if root is not None else academy_root()
    path = base / "datasets" / "meridian_kb_questions.json"
    return json.loads(path.read_text(encoding="utf-8"))


def extract_pdf(path: Path | str) -> list[str]:
    """Extract one string per PDF page using pypdf; scanned pages remain empty."""
    from pypdf import PdfReader

    return [(page.extract_text() or "") for page in PdfReader(str(path)).pages]


def word_count(text: str) -> int:
    """Count whitespace-delimited words for corpus-size checks."""
    return len(text.split())
