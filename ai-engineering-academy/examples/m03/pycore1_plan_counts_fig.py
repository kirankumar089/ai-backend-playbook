"""Figure for lesson m03/python-core-review: ticket plan counts as a bar chart.

Data source: examples/m03/out/pycore1_tickets_plan_counts.txt, the captured
output of pycore1_tickets_plan_counts.py (run via tools/capture.py), so the
figure plots exactly the numbers quoted in the lesson.

Run from examples/m03:  python pycore1_plan_counts_fig.py
Writes: assets/img/m03/pycore1_plan_counts.png
"""
from pathlib import Path

import matplotlib.pyplot as plt

from figstyle import PALETTE, ROOT, save, setup

OUT_TXT = ROOT / "examples" / "m03" / "out" / "pycore1_tickets_plan_counts.txt"


def load_counts(path):
    """Read the captured output and pull the plan counts, in file order."""
    counts = []
    for line in path.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition(":")
        if sep and name.strip() in {"enterprise", "free", "pro"}:
            counts.append((name.strip(), int(value)))
    if len(counts) != 3:
        raise SystemExit(f"expected 3 plan counts in {path}, found {len(counts)}")
    return counts


def main():
    setup()
    counts = load_counts(OUT_TXT)
    plans = [name for name, _ in counts]
    rows = [value for _, value in counts]
    total = sum(rows)
    print("plotted plan counts:", dict(counts), "total:", total)

    fig, ax = plt.subplots()
    bars = ax.bar(plans, rows, width=0.55, color=PALETTE[0], edgecolor="white")
    for bar, value in zip(bars, rows):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:,}",
            ha="center", va="bottom", fontsize=10.5,
        )
    ax.set_title(f"Plan labels in the 2,080 rows of tickets_raw.csv (after normalize)")
    ax.set_ylabel("rows")
    ax.set_ylim(0, max(rows) * 1.15)
    ax.grid(axis="x", visible=False)
    save(fig, "m03/pycore1_plan_counts")


if __name__ == "__main__":
    main()
