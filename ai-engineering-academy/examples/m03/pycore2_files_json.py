"""
Module 3, lesson "Decorators, exceptions, file handling and JSON" - files and JSON, measured.

    python pycore2_files_json.py

Sections:
  A. pathlib and encodings: paths that work on Windows and macOS, and why every
     open() in this course names encoding="utf-8".
  B. JSON round trips: what the json module represents, and what it cannot.
  C. JSON lines (NDJSON): one record per line, why logs and datasets like it,
     and what a truncated file costs.
  D. Reading a big file line by line: measured peak memory for three strategies,
     then the arithmetic that scales it to a 1 GB file (arithmetic, not measured).

Every path printed here is relative, so the same output appears on Windows and macOS.
"""
import json
import tempfile
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

LINE = json.dumps({"ts": "2026-03-14T09:12:00Z", "ticket": "T-00042", "channel": "email",
                   "subject": "cannot log in after password reset", "minutes": 51.7})
LINE_BYTES = len(LINE.encode("utf-8")) + 1          # + the newline
N_LINES = 20_000                                    # size of the memory-measurement file


def demo_paths(tmp):
    print("A. pathlib and encodings")
    folder = tmp / "reports"
    folder.mkdir()
    (folder / "week_01.txt").write_text("cafe - naive (plain ASCII so this prints anywhere)\n", encoding="utf-8")
    (folder / "week_02.txt").write_text("second week\n", encoding="utf-8")
    for p in sorted(folder.glob("*.txt")):
        print(f"    found {p.name} ({p.stat().st_size} bytes)")
    print(f"    p.name / p.suffix: week_01.txt -> name {(folder / 'week_01.txt').stem}, "
          f"suffix {(folder / 'week_01.txt').suffix}")
    print(f"    with_suffix('.csv'): {(folder / 'week_01.txt').with_suffix('.csv').name}")
    print(f"    (folder / '..' / 'datasets').resolve().name = "
          f"{(folder / '..' / 'datasets').resolve().name}   (no manual '/' or backslash joining)")
    print('    every read/write above passed encoding="utf-8"; before Python 3.15 open()')
    print('    without an encoding used the machine\'s locale encoding (often cp1252 on Windows).')


def demo_json_roundtrip(tmp):
    print()
    print("B. JSON round trips: what survives, and what does not")
    ticket = {"ticket_id": "T-00042", "priority": "high", "minutes": 51.7,
              "tags": ["login", "password"], "escalate": False, "note": None}
    text = json.dumps(ticket, indent=2, sort_keys=True)
    back = json.loads(text)
    print(f"    round trip equal: {back == ticket}")
    print(f"    sorted+indented bytes: {len(text)} chars")

    def attempt(label, fn):
        try:
            print(f"    {label}: {fn()}")
        except Exception as exc:  # noqa: BLE001 - the demo prints whatever each attempt does
            print(f"    {label}: raises {type(exc).__name__}")

    attempt("datetime value  ", lambda: json.dumps({"at": datetime(2026, 3, 14, 9, 12, tzinfo=timezone.utc)}))
    attempt("with default=str", lambda: json.dumps({"at": datetime(2026, 3, 14, 9, 12)}, default=str))
    attempt("with isoformat   ",
            lambda: json.dumps({"at": datetime(2026, 3, 14, 9, 12).isoformat()}))
    attempt("a set           ", lambda: json.dumps({"tags": {"login", "password"}}))

    as_text = json.dumps([("login", 51.7), ("spam", 0.0)])
    print(f"    tuple  -> JSON -> back: {json.loads(as_text)}   (types: "
          f"{', '.join(type(v).__name__ for v in json.loads(as_text)[0])})")

    nan_text = json.dumps({"minutes": float("nan")})
    print(f"    float('nan') dumped  : {nan_text}   (Python's default writes NaN)")
    print(f"    loaded back          : {json.loads(nan_text)['minutes']} (type {type(json.loads(nan_text)['minutes']).__name__})")

    int_key_text = json.dumps({1: "first", 2: "second"})
    print(f"    int keys dumped      : {int_key_text}")
    print(f"    loaded back          : {json.loads(int_key_text)}  (keys are now strings)")

    bad = '{"ticket_id": "T-1", "minutes": 51.7'          # truncated on purpose
    try:
        json.loads(bad)
    except json.JSONDecodeError as exc:
        print(f"    malformed JSON       : {type(exc).__name__}: {exc.msg} (line {exc.lineno}, col {exc.colno})")


def demo_jsonl(tmp):
    print()
    print("C. JSON lines: one record per line")
    path = tmp / "events.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(LINE + "\n")
        f.write(json.dumps({"ts": "2026-03-14T09:13:00Z", "ticket": "T-00043", "channel": "chat",
                            "subject": "table cannot be sorted", "minutes": 12.0}) + "\n")
    with path.open("a", encoding="utf-8", newline="\n") as f:   # append: logs grow this way
        f.write(json.dumps({"ts": "2026-03-14T09:14:00Z", "ticket": "T-00044", "channel": "phone",
                            "subject": "refund requested", "minutes": 3.5}) + "\n")
    n_lines, total = 0, 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            n_lines += 1
            total += record["minutes"]
    print(f"    {n_lines} records, {LINE_BYTES}-byte lines, total minutes {total:.1f}")
    print(f"    line length: {LINE_BYTES} bytes (measured from LINE)")

    raw = path.read_bytes()
    truncated = raw[:-12]                                # pretend the process died mid-write
    (tmp / "truncated.jsonl").write_bytes(truncated)
    ok, skipped = 0, 0
    with (tmp / "truncated.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            try:
                json.loads(line)
                ok += 1
            except json.JSONDecodeError:
                skipped += 1
    print(f"    truncated copy ({len(truncated)} of {len(raw)} bytes): {ok} records read, "
          f"{skipped} bad line skipped - the damage stops at the broken line")


def measure_peak(fn):
    """Peak memory traced while fn() runs. Used by demo_memory AND by the figure script
    (pycore2_files_fig_memory.py imports this), so the lesson's captured output and the
    figure always show the same numbers."""
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def demo_memory(tmp, n_lines=N_LINES):
    print()
    print("D. Reading a big file line by line: measured peak memory")
    path = tmp / "big.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for i in range(n_lines):
            f.write(LINE + "\n")
    size = path.stat().st_size
    print(f"    test file: {n_lines} lines x {LINE_BYTES} bytes = {size:,} bytes "
          f"({size / 1024 / 1024:.1f} MB)")

    def read_text_split():
        return Path(path).read_text(encoding="utf-8").splitlines()

    def read_lines():
        with path.open("r", encoding="utf-8") as f:
            return f.readlines()

    def iterate():
        total = 0
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                total += len(line)
        return total

    peaks = {}
    for label, fn in (("read_text().splitlines()", read_text_split),
                      ("f.readlines()         ", read_lines),
                      ("for line in f         ", iterate)):
        peak = measure_peak(fn)
        peaks[label] = peak
        share = peak / size
        shown = f"{share:.1f}x the file" if share >= 0.1 else f"{share * 100:.1f}% of the file"
        print(f"    {label}: peak {peak / 1024 ** 2:6.2f} MB ({shown})")

    ratio = peaks["f.readlines()         "] / peaks["for line in f         "]
    print(f"    readlines() holds about {round(ratio, -1):.0f}x more memory than iterating the file")

    one_gb = 1024 ** 3
    print(f"    ARITHMETIC (not measured at 1 GB): a 1 GB file of {LINE_BYTES}-byte lines has "
          f"about {one_gb // LINE_BYTES:,} lines;")
    print(f"    readlines() peak scales to about "
          f"{peaks['f.readlines()         '] * (one_gb / size) / 1024 ** 3:.1f} GB of RAM -")
    print(f"    iterating stays at about "
          f"{peaks['for line in f         '] * (one_gb / size) / 1024 ** 2:.1f} MB.")
    print("    (Memory numbers are for THIS Python build and these object sizes;")
    print("     the ratio is the durable fact, the absolute bytes are not.)")


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        demo_paths(tmp)
        demo_json_roundtrip(tmp)
        demo_jsonl(tmp)
        demo_memory(tmp)


if __name__ == "__main__":
    main()
