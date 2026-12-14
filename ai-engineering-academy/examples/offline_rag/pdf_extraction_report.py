"""Print the actual pypdf extraction diagnostics for the four generated PDFs."""
from __future__ import annotations

import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "datasets" / "meridian_kb" / "pdf"
PDF_NAMES = ("handbook.pdf", "invoice_faq.pdf", "messy_runbook.pdf", "scanned_notice.pdf")


def extracted(path: Path) -> list[str]:
    return [(page.extract_text() or "") for page in PdfReader(str(path)).pages]


def repeated_edge(lines: list[str]) -> tuple[str, int, str, int]:
    edges = [[line.strip() for line in page.splitlines() if line.strip()] for page in lines]
    firsts = [items[0] for items in edges if items]
    lasts = [items[-1] for items in edges if items]
    def repeated(values: list[str]) -> tuple[str, int]:
        counts = {value: values.count(value) for value in values}
        label, count = max(counts.items(), key=lambda pair: (pair[1], pair[0])) if counts else ("none", 0)
        return label, count if count > 1 else 0
    first, first_count = repeated(firsts)
    last, last_count = repeated(lasts)
    return first, first_count, last, last_count


def main() -> None:
    for name in PDF_NAMES:
        pages = extracted(PDF_DIR / name)
        char_count = sum(len(page) for page in pages)
        print(f"PDF: {name}")
        print(f"Pages: {len(pages)}")
        print(f"Extracted characters: {char_count}")
        lines = [line.strip() for page in pages for line in page.splitlines() if line.strip()]
        print("First 12 extracted lines:")
        if lines:
            for line in lines[:12]:
                print(f"  {line}")
        else:
            print("  (none)")
        first, first_count, last, last_count = repeated_edge(pages)
        print(f"Repeated page-first header: {first_count} pages; text={first}")
        normalized_footers = [re.sub(r"PAGE \d+ OF 4", "PAGE # OF 4", line.strip()) for page in pages for line in page.splitlines() if "RUNBOOK COPY - PAGE" in line]
        footer_count = max((normalized_footers.count(value) for value in normalized_footers), default=0)
        if footer_count > 1:
            print(f"Repeated page-numbered footer pattern: {footer_count} pages; text={max(set(normalized_footers), key=normalized_footers.count)}")
        else:
            print(f"Repeated page-last footer: {last_count} pages; text={last}")
        joined = "\n".join(pages)
        hyphen_count = len(re.findall(r"(?m)(?<=-)\n\s*[A-Za-z]", joined))
        print(f"Hyphenated line breaks counted: {hyphen_count}")
        print()


if __name__ == "__main__":
    main()
