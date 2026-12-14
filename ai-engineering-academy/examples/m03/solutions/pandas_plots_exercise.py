"""
Reference solution for the matplotlib-seaborn exercise (lesson m03/matplotlib-seaborn).

    python solutions/pandas_plots_exercise.py   (run from examples/m03)

Try the exercise before reading this. The plots themselves you draw in your notebook; this script
prints the numbers a correct figure must show, so you can check your drawing against the data.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent          # examples/m03/solutions/
sys.path.insert(0, str(HERE.parent))            # examples/m03, where tickets_pipeline.py lives
from tickets_pipeline import load_raw, clean     # noqa: E402

ROOT = HERE.parents[2]                          # the academy root (datasets/)
PENGUINS = ROOT / "datasets" / "penguins.csv"


def main():
    df, _ = clean(load_raw())
    pen = pd.read_csv(PENGUINS, encoding="utf-8")

    print("== part 1: a histogram of flipper_length_mm, counted by hand first ==")
    flip = pen["flipper_length_mm"].dropna()
    edges = list(range(170, 250, 10))                       # 170, 180, ... 240
    by_hand = {}
    for v in flip:
        for lo, hi in zip(edges, edges[1:]):
            if lo <= v < hi:
                by_hand[lo] = by_hand.get(lo, 0) + 1
                break
    print("bins (mm):", {k: by_hand.get(k, 0) for k in edges[:-1]})
    counts, _ = np.histogram(flip, bins=edges)              # what matplotlib's hist() computes
    print("np.histogram with the same edges:", counts.tolist())
    print("your figure should show the tallest bar at 190-200 mm,", int(counts.max()), "penguins")

    print("\n== part 2: a box plot is five numbers - check yours for enterprise first_response_min ==")
    ent = df.loc[df["plan"] == "enterprise", "first_response_min"]
    d = ent.describe(percentiles=[0.25, 0.5, 0.75])
    print("min", round(float(d['min']), 1), "| q1", round(float(d['25%']), 1), "| median", round(float(d['50%']), 1),
          "| q3", round(float(d['75%']), 1), "| max", round(float(d['max']), 1))
    print("the box in your plot spans q1..q3 with a line at the median; log scale or linear, the numbers are these")

    print("\n== part 3: the truncated-axis lie, in arithmetic ==")
    med = df.groupby("plan")["first_response_min"].median()
    print("medians (minutes):", {p: round(float(med[p]), 1) for p in ['enterprise', 'pro', 'free']})
    full = float(med['free'])
    axis_start = 50.0
    visible = (full - axis_start) / full
    print(f"with the axis starting at {axis_start:.0f}, the free bar shows {(full - axis_start):.0f} of {full:.0f} minutes",
          f"= {visible:.0%} of its true height")
    print(f"enterprise ({float(med['enterprise']):.0f} min) is below the axis start entirely: drawn as nothing")
    print("a bar chart encodes value by LENGTH from zero; cut the length and you cut the value")

    print("\n== part 4: the same tickets per month instead of per week ==")
    monthly = df.resample("ME", on="created_at").size()
    print(monthly.to_string())
    print("5 full months (Jan-May, May partial: data ends 4 May); a monthly view smooths the weekly noise")


if __name__ == "__main__":
    main()
