"""
Module 0 - why every open() in this course names its encoding.

A text file is bytes; an *encoding* is the rule that turns bytes into characters. If the writer and the reader disagree,
you get garbage, or an error. Before Python 3.15, open() without an encoding used the machine's locale code page
(Windows: often cp1252). Python 3.15 changed the default to UTF-8. Code that names the encoding behaves the same everywhere.
"""
import tempfile
from pathlib import Path

TEXT = "café – naïve"            # 'cafe - naive' with an accent, an en dash and a diaeresis (escaped so this file is plain ASCII)


def main():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "note.txt"
        path.write_text(TEXT, encoding="utf-8")
        raw = path.read_bytes()
        print("bytes on disk      ", raw)
        print("read as utf-8      ", ascii(path.read_text(encoding="utf-8")), "  <- what was written")
        print("read as cp1252     ", ascii(path.read_text(encoding="cp1252", errors="replace")), "  <- what an old Windows default would show")
        try:
            path.read_text(encoding="ascii")
        except UnicodeDecodeError as e:
            print("read as ascii      ", "UnicodeDecodeError:", e.reason, "at byte", e.start)
        print("round trip equal   ", path.read_text(encoding="utf-8") == TEXT)


if __name__ == "__main__":
    main()
