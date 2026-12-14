"""
Module 3, lesson matplotlib-seaborn - three ways a chart can lie, each fixed by the same data drawn honestly.

    python pandas_fig_lying.py          (run from examples/m03; writes four PNGs into assets/img/m03/)

  pandas_lie_truncated.png       a bar chart whose y-axis starts above zero exaggerates differences
  pandas_lie_dualaxis_bad.png    a second y-axis can make two series look locked together
  pandas_lie_dualaxis_good.png   the same two series in stacked panels, one honest scale each
  pandas_lie_overlap.png         too many opaque points hide the very structure you plotted to see

Every "bad" panel is drawn from the same data as the "good" panel next to it in the lesson. The only
thing that changed is the drawing - which is exactly why a reader must look at scales, axes and ink.
"""
import matplotlib.pyplot as plt
import pandas as pd

from figstyle import PALETTE, save
from tickets_pipeline import load_raw, clean

WEEK = None   # set in main(): the weekly aggregates both figures below use


def truncated_bars(df):
    med = df.groupby("plan")["first_response_min"].median()
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.9))
    fig.suptitle("Same data, two axis choices: median first response by plan", fontweight="bold")
    for ax, ylim, title in ((axes[0], (80, 260), "Bad: y-axis starts at 80 minutes"),
                            (axes[1], (0, 260), "Good: y-axis starts at 0")):
        bars = ax.bar(med.index, med.values, color=PALETTE[0], width=0.55)
        for b, v in zip(bars, med.values):
            if v >= ylim[0]:
                ax.text(b.get_x() + b.get_width() / 2, v + 5, f"{v:.0f}", ha="center", fontsize=9)
        ax.set_ylim(*ylim)
        ax.set_ylabel("first response (minutes)")
        ax.set_title(title, fontsize=10.5)
    axes[0].annotate("enterprise: 19 - below the axis start, so invisible",
                     xy=(0, 82), xytext=(-4, 66), textcoords="offset points", fontsize=8.5,
                     arrowprops=dict(arrowstyle="->", color="0.35", lw=0.8))
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    save(fig, "m03/pandas_lie_truncated")


def dual_axis(df):
    weekly = df.resample("W", on="created_at").agg(tickets=("ticket_id", "count"),
                                                   median_hours=("resolution_hours", "median")).iloc[:-1]
    r = float(weekly["tickets"].corr(weekly["median_hours"]))
    print(f"dual-axis lie: weekly tickets vs weekly median resolution correlate at r={r:.2f} over the "
          f"{len(weekly)} full weeks - weak, yet a tuned twin axis makes them look related")

    # BAD: one panel, two y-axes. The left axis is stretched and the right axis squeezed until both
    # series span the panel, so the two lines weave around each other and LOOK related.
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax2 = ax.twinx()
    l1, = ax.plot(weekly.index, weekly["tickets"], color=PALETTE[0], marker="o", markersize=3.5, linewidth=1.6)
    l2, = ax2.plot(weekly.index, weekly["median_hours"], color=PALETTE[1], marker="s", markersize=3.5,
                   linewidth=1.6, linestyle="--")
    ax.set_ylim(85, 145)          # stretch the ticket line across most of the panel
    ax2.set_ylim(24.5, 39.5)      # squeeze the hours line so it spans exactly the same height
    ax2.grid(False)
    ax.set_title("Bad: two y-axes, each tuned until both lines span the panel", fontsize=10.5)
    ax.set_ylabel("tickets per week", color=PALETTE[0])
    ax2.set_ylabel("median resolution (hours)", color=PALETTE[1])
    ax.tick_params(axis="x", rotation=45)
    ax.legend([l1, l2], ["tickets per week (left axis)", "median resolution, hours (right axis)"],
              loc="upper center", bbox_to_anchor=(0.5, -0.34), ncols=2, fontsize=8.5)
    fig.subplots_adjust(bottom=0.34)
    save(fig, "m03/pandas_lie_dualaxis_bad")

    # GOOD: the same two series, stacked panels sharing the x-axis, one honest scale each.
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True)
    a1.plot(weekly.index, weekly["tickets"], color=PALETTE[0], marker="o", markersize=3.5, linewidth=1.6)
    a1.set_ylabel("tickets\nper week")
    a1.set_title(f"Good: the same two series, stacked, one scale each (r = {r:.2f})", fontsize=10.5)
    a2.plot(weekly.index, weekly["median_hours"], color=PALETTE[1], marker="s", markersize=3.5,
            linewidth=1.6, linestyle="--")
    a2.set_ylabel("median\nresolution (h)")
    a2.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save(fig, "m03/pandas_lie_dualaxis_good")


def overplotting(df):
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0), sharex=True, sharey=True)
    fig.suptitle("The same 2,000 tickets: first response vs resolution time (both axes log scale)", fontweight="bold")
    x = df["first_response_min"]
    y = df["resolution_hours"]
    axes[0].scatter(x, y, s=42, color=PALETTE[0], linewidths=0)
    axes[0].set_title("Bad: 2,000 points, fully opaque, one size", fontsize=10.5)
    axes[1].scatter(x, y, s=11, color=PALETTE[0], alpha=0.22, linewidths=0)
    axes[1].set_title("Good: smaller points, 22% opacity", fontsize=10.5)
    for ax in axes:
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("first response (minutes, log scale)")
    axes[0].set_ylabel("resolution time (hours, log scale)")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "m03/pandas_lie_overlap")


def main():
    df, _ = clean(load_raw())
    truncated_bars(df)
    dual_axis(df)
    overplotting(df)


if __name__ == "__main__":
    main()
