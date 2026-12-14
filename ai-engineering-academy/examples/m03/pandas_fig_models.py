"""
Module 3, lesson matplotlib-seaborn - four questions, four plot types, two datasets.

    python pandas_fig_models.py         (run from examples/m03; writes assets/img/m03/pandas_plot_models.png)

Every plot answers ONE question. The figure shows the four questions the lesson names and the
default plot type for each. Data: the cleaned Meridian tickets and the penguins dataset.
Units are in the axis labels: a chart without units is not finished.
"""
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from figstyle import MARKERS, PALETTE, ROOT, save
from tickets_pipeline import load_raw, clean

PENGUINS = ROOT / "datasets" / "penguins.csv"


def main():
    df, _ = clean(load_raw())
    pen = pd.read_csv(PENGUINS, encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6.6))
    fig.suptitle("Four questions, four plots", fontweight="bold")

    ax = axes[0][0]
    weekly = df.resample("W", on="created_at").size()
    ax.plot(weekly.index, weekly.values, color=PALETTE[0], marker="o", markersize=3.5, linewidth=1.6)
    ax.set_title("Change over time: tickets opened per week", fontsize=10.5)
    ax.set_ylabel("tickets")
    ax.tick_params(axis="x", rotation=45)
    ax.annotate("partial week\n(data ends 4 May)", xy=(weekly.index[-1], weekly.values[-1]),
                xytext=(-58, 18), textcoords="offset points", fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color="0.35", lw=0.8))

    ax = axes[0][1]
    for i, (species, sub) in enumerate(pen.groupby("species", observed=True)):
        ax.scatter(sub["flipper_length_mm"], sub["body_mass_g"], s=14, linewidths=0.4,
                   color=PALETTE[i], marker=MARKERS[i], label=species, alpha=0.85)
    ax.set_title("Relationship: flipper length vs body mass", fontsize=10.5)
    ax.set_xlabel("flipper length (mm)")
    ax.set_ylabel("body mass (g)")
    ax.legend(title="species")

    ax = axes[1][0]
    ax.hist(pen["body_mass_g"].dropna(), bins=20, color=PALETTE[0], edgecolor="white", linewidth=0.6)
    ax.set_title("Distribution: penguin body mass", fontsize=10.5)
    ax.set_xlabel("body mass (g)")
    ax.set_ylabel("penguins")

    ax = axes[1][1]
    med = df.groupby("plan")["first_response_min"].median()
    bars = ax.bar(med.index, med.values, color=PALETTE[0], width=0.55)
    for b, v in zip(bars, med.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 6, f"{v:.0f} min", ha="center", fontsize=9)
    ax.set_title("Comparison: median first response by plan", fontsize=10.5)
    ax.set_ylabel("first response (minutes, median)")
    ax.set_ylim(0, 280)

    fig.tight_layout(rect=(0, 0, 1, 0.96))
    print("wrote", save(fig, "m03/pandas_plot_models").relative_to(ROOT))


if __name__ == "__main__":
    main()
