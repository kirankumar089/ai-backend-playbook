"""
Module 3, lesson matplotlib-seaborn - plotting the cleaned Meridian tickets.

    python pandas_fig_tickets.py        (run from examples/m03; writes two PNGs into assets/img/m03/)

  pandas_tickets_weekly.png    tickets opened per week (bar: a count per bucket)
  pandas_response_log.png      first-response time by plan, box plots on a log axis, and WHY log

The partial last week (data ends 4 May 2026) is dropped from both charts and said so in the caption:
a bar for a week that has only just started would read as a collapse in ticket volume.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from figstyle import PALETTE, save
from tickets_pipeline import load_raw, clean


def main():
    df, _ = clean(load_raw())

    weekly = df.resample("W", on="created_at").size().iloc[:-1]      # drop the partial week
    fig, ax = plt.subplots(figsize=(7.6, 3.9))
    ax.bar(weekly.index, weekly.values, width=5.0, color=PALETTE[0])
    ax.set_title("Tickets opened per week (17 full weeks)")
    ax.set_ylabel("tickets opened")
    mean = float(weekly.mean())
    ax.axhline(mean, color="0.35", linewidth=1.0, linestyle="--")
    ax.text(weekly.index[2], mean + 3, f"mean {mean:.0f}/week", fontsize=9, color="0.25")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save(fig, "m03/pandas_tickets_weekly")

    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    plans = ["enterprise", "pro", "free"]
    data = [df.loc[df["plan"] == p, "first_response_min"].dropna() for p in plans]
    bp = ax.boxplot(data, tick_labels=plans, showfliers=False, widths=0.5, patch_artist=True,
                    medianprops=dict(color="black", linewidth=1.2))
    for patch in bp["boxes"]:
        patch.set_facecolor(PALETTE[0])
        patch.set_alpha(0.55)
        patch.set_edgecolor("0.25")
    med = df.groupby("plan")["first_response_min"].median()
    for i, p in enumerate(plans):
        m = float(med[p])
        ax.text(i + 1, m * 1.12, f"{m:.0f} min", ha="center", fontsize=9)
    ax.set_yscale("log")
    ax.set_yticks([10, 30, 100, 300, 1000])
    ax.set_yticklabels(["10", "30", "100", "300", "1000"])
    ax.set_title("First-response time by plan (log scale)")
    ax.set_ylabel("first response (minutes, log scale)")
    fig.tight_layout()
    print("response by plan, medians:", {p: round(float(med[p]), 1) for p in plans})
    print("free median / enterprise median =", round(float(med["free"]) / float(med["enterprise"]), 1),
          "times; on a log axis the gap of", round(float(np.log10(med['free'] / med['enterprise'])), 2),
          "decades is one readable step")
    save(fig, "m03/pandas_response_log")


if __name__ == "__main__":
    main()
