"""
Module 3, lesson "Decorators, exceptions, file handling and JSON" - writes the small
JSON Lines file the lesson's exercise reads.

    python pycore2_make_tickets_jsonl.py      (run from examples/m03)

It reads the first 30 ticket_id-sorted rows of datasets/tickets_clean.csv (SYNTHETIC
data: see datasets/README.md) and writes, in examples/m03/data/:
  pycore2_tickets.jsonl        29 good records + ONE deliberately malformed line
                               (file line 12), because real files contain broken
                               lines and the lesson-4 exercise must survive one;
  pycore2_tickets_clean.jsonl  the same 30 records, all well-formed (used by the
                               packaging lesson's command-line demo, where the
                               STRICT loader must succeed).

Deterministic: the row choice and the malformed line are fixed, so every run writes
byte-identical output. Delete the data files and re-run to regenerate them.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # the academy root (examples/m03 -> ..)
SRC = ROOT / "datasets" / "tickets_clean.csv"
OUT = HERE / "data" / "pycore2_tickets.jsonl"
OUT_CLEAN = HERE / "data" / "pycore2_tickets_clean.jsonl"
N_ROWS = 30
MALFORMED_AFTER = 11                        # the 12th data line is deliberately broken

# JSONL record fields, and the CSV column each comes from ("minutes" is the
# ticket's first-response time in minutes - the field the loaders summarise).
FIELDS = {"ticket_id": "ticket_id", "created_at": "created_at", "plan": "plan",
          "channel": "channel", "priority": "priority", "subject": "subject",
          "minutes": "first_response_min"}


def main():
    rows = []
    with SRC.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append({k: row[col] for k, col in FIELDS.items()})
    rows.sort(key=lambda r: r["ticket_id"])
    rows = rows[:N_ROWS]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for i, row in enumerate(rows, start=1):
            if i == MALFORMED_AFTER + 1:    # a truncated write: the closing brace is missing
                f.write('{"ticket_id": "T-BROKEN", "channel": "chat", "subject": "cut"\n')
            else:
                f.write(json.dumps(row, sort_keys=True) + "\n")
    OUT_CLEAN.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows),
                         encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {N_ROWS} records + 1 malformed line "
          f"(file line {MALFORMED_AFTER + 1})")
    print(f"wrote {OUT_CLEAN.relative_to(ROOT)}: {N_ROWS} records, all well-formed")
    print(f"size: {OUT.stat().st_size} bytes, fields per record: {', '.join(sorted(FIELDS))}")
    with OUT.open("r", encoding="utf-8") as f:
        first = json.loads(next(f))
    print(f"first record: {dict(sorted(first.items()))}")


if __name__ == "__main__":
    main()
