"""
Module 3, lesson "Decorators, exceptions, file handling and JSON" - the memory figure.

    python pycore2_files_fig_memory.py      (run from examples/m03)

Draws the peak-memory comparison of three ways of reading the same JSONL file. It
imports the measurement function from pycore2_files_json.py, so the figure and the
lesson's captured output always show the same numbers.

Writes assets/img/m03/pycore2_files_memory.png.
"""
import tempfile
from pathlib import Path

import pycore2_files_json as m  # local module: the measurements live there
from figstyle import setup, save  # noqa: I100 - local module
import matplotlib.pyplot as plt


def read_text_split(path):
    return path.read_text(encoding="utf-8").splitlines()


def read_lines(path):
    with path.open("r", encoding="utf-8") as f:
        return f.readlines()


def iterate(path):
    total = 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            total += len(line)
    return total


def main():
    setup()
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "big.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as f:
            for _ in range(m.N_LINES):
                f.write(m.LINE + "\n")
        size = path.stat().st_size
        names = ["path.read_text()\n.splitlines()", "f.readlines()", "for line in f"]
        peaks = [m.measure_peak(lambda: fn(path)) for fn in (read_text_split, read_lines, iterate)]

    mb = [p / 1024 ** 2 for p in peaks]
    colors = ["#4f46e5", "#0891b2", "#16a34a"]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    bars = ax.bar(names, mb, color=colors, edgecolor="black", linewidth=0.6)
    for bar, v in zip(bars, mb):
        ax.text(bar.get_x() + bar.get_width() / 2, v + max(mb) * 0.02, f"{v:.2f} MB",
                ha="center", va="bottom", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("peak memory while reading (MB, measured with tracemalloc)")
    ax.set_title(f"Peak memory reading one {m.N_LINES:,}-line JSONL file "
                 f"({size / 1024 ** 2:.1f} MB on disk)")
    ax.set_ylim(0, max(mb) * 1.22)
    ax.grid(axis="y", alpha=0.4)
    ax.set_axisbelow(True)
    fig.tight_layout()
    out = save(fig, "m03/pycore2_files_memory")
    print(f"wrote {out.relative_to(out.parents[2])}")
    print("peaks (MB):", [round(v, 2) for v in mb])


if __name__ == "__main__":
    main()
