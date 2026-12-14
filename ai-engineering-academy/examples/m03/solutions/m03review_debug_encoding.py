"""
Module 3 REVIEW (m03review) - debugging scenario 6: a file read with the wrong encoding.

    python solutions/m03review_debug_encoding.py      (run from examples/m03)

THE BUG (taught in m03/decorators-exceptions-files-json): one service writes a
small CSV with encoding="utf-8"; another service reads it without naming an
encoding. Before Python 3.15, open() then used the machine's LOCALE encoding -
cp1252 on a typical Windows machine, UTF-8 on this author's Mac - so the read
is machine-dependent. The author's Mac cannot reproduce the Windows failure
naturally, so this script NAMES cp1252 and ascii explicitly to produce the same
failures on any machine: the mechanism is the one the lesson taught.

Non-ASCII bytes are printed with ascii()/repr() so this capture stays pure
ASCII. Deterministic.
"""
import csv
import tempfile
from pathlib import Path

ROW = {"ticket_id": "T-077", "subject": "Café Menú does not load", "minutes": "12"}
# the subject contains two non-ASCII characters (accented e, accented u)


def main():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "ticket.csv"
        with open(path, "w", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=list(ROW)).writeheader()
            csv.DictWriter(f, fieldnames=list(ROW)).writerow(ROW)
        print("written with encoding='utf-8'; the subject is:",
              ascii(ROW["subject"]))

        print()
        print("A. the healthy reader names the same encoding the writer used:")
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        print("   read with encoding='utf-8' -> subject:", ascii(rows[0]["subject"]))

        print()
        print("B. the broken reader: a Windows program using the cp1252 code page")
        print("   (open() without encoding used the locale encoding before Python 3.15):")
        with open(path, encoding="cp1252", newline="") as f:
            rows = list(csv.DictReader(f))
        print("   read with encoding='cp1252' -> subject:", ascii(rows[0]["subject"]))
        print("   <- no error: every byte mapped to SOME character, so the subject is")
        print("      quietly corrupted ('Cafe Menu' with two mangled accents). The CSV is")
        print("      still 'valid' - the damage is invisible until a person looks at it.")

        print()
        print("C. a reader under an ASCII locale, or a parser that insists on ASCII:")
        try:
            with open(path, encoding="ascii", newline="") as f:
                list(csv.DictReader(f))
            print("   ERROR: the ascii read should have failed")
        except UnicodeDecodeError as exc:
            print(f"   read with encoding='ascii' -> {type(exc).__name__}: {exc}")
        print("   <- the other direction: a crash on a file that is perfectly valid UTF-8.")

        print()
        print("the diagnosis: bytes on disk are not text; an encoding is the AGREEMENT")
        print("between writer and reader. Name it on both ends: encoding='utf-8' on every")
        print("open(), and newline='' with the csv module. If a read fails or garbles,")
        print("ask what encoding the file was written with before changing anything else.")
        print()
        print("the fixes, in order of preference:")
        print("   1. always name encoding='utf-8' (or the file's real encoding) explicitly;")
        print("   2. keep data interchange in UTF-8, and reject anything else at the boundary;")
        print("   3. on Python 3.15+ the default became UTF-8, but naming it costs nothing")
        print("      and still documents the intent.")
        print()
        print("prevention: grep the codebase for open( calls without encoding= - each one is")
        print("a file whose meaning depends on which machine runs the code.")


if __name__ == "__main__":
    main()
