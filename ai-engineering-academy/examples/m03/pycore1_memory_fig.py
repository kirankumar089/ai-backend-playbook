"""Figure for lesson m03/iterators-generators-comprehensions: memory comparison.

Data source: examples/m03/out/pycore1_memory_measure.txt, the captured output
of pycore1_memory_measure.py (run via tools/capture.py), so the figure plots
exactly the numbers quoted in the lesson. Two panels are used because shallow
object size and traced peak are different measures; each panel gets its own
log-scale axis. Bars are directly labelled, so colour is not the only encoding.

Run from examples/m03:  python pycore1_memory_fig.py
Writes: assets/img/m03/pycore1_memory.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from figstyle import PALETTE, ROOT, save, setup

OUT_TXT = ROOT / "examples" / "m03" / "out" / "pycore1_memory_measure.txt"


def load_sizes(path):
    """Read the captured output into the four numbers the figure needs."""
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition(":")
        if sep:
            values[name.strip()] = int(value)
    needed = {
        "list": values["list shallow bytes"],
        "generator": values["generator shallow bytes"],
        "list traced": values["list traced peak bytes"],
        "generator traced": values["generator traced peak bytes"],
    }
    return needed


def label_bytes(size):
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    if size >= 1024:
        return f"{size / 1024:.0f} kB"
    return f"{size} B"


def main():
    setup()
    sizes = load_sizes(OUT_TXT)
    print("plotted sizes:", sizes)

    groups = ["list comprehension", "generator expression"]
    shallow = [sizes["list"], sizes["generator"]]
    traced = [sizes["list traced"], sizes["generator traced"]]

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6))
    x = np.arange(len(groups))

    for ax, numbers, title in (
        (axes[0], shallow, "shallow object size (sys.getsizeof)"),
        (axes[1], traced, "traced peak (tracemalloc)"),
    ):
        bars = ax.bar(x, numbers, width=0.5, color=[PALETTE[0], PALETTE[1]],
                      edgecolor="white", tick_label=["list", "generator"])
        for bar, size in zip(bars, numbers):
            text = f"{size:,}"
            if label_bytes(size) != text:
                text += f"\n{label_bytes(size)}"
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                size,
                text,
                ha="center", va="bottom", fontsize=9,
            )
        ax.set_yscale("log")
        ax.set_ylim(50, max(numbers) * 12)
        ax.set_title(title)
        ax.grid(axis="x", visible=False)

    axes[0].set_ylabel("bytes (log scale)")
    fig.suptitle("Same 100,000 values, eager list vs lazy generator", y=1.02)
    save(fig, "m03/pycore1_memory")


if __name__ == "__main__":
    main()
