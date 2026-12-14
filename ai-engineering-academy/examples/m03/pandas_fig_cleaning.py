"""
Module 3, lesson pandas-cleaning - two figures that carry the evidence for two cleaning decisions.

    python pandas_fig_cleaning.py       (run from examples/m03; writes two PNGs into assets/img/m03/)

  pandas_plan_spellings.png   the 12 spellings of 'plan' in the RAW export (evidence for fix 1)
  pandas_unit_errors.png      resolution_hours by priority on a log axis, with the 12 rows that the
                              10x-median test flags drawn as open circles (evidence for fix 7)

The unit-error chart is generated from the RAW file with the same rule the pipeline uses, so a reader
can see that the rule separates the 12 planted unit errors from everything else without a spoiler file.
"""
import matplotlib.pyplot as plt
import pandas as pd

from figstyle import PALETTE, save
from tickets_pipeline import UNIT_ERROR_RATIO, load_raw

RAW = None   # set in main()


def plan_spellings(raw):
    vc = raw["plan"].value_counts()
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    bars = ax.bar(vc.index, vc.values, color=PALETTE[0], width=0.65)
    for b, v in zip(bars, vc.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 12, str(v), ha="center", fontsize=8.5)
    ax.set_title("One column, 12 spellings: the raw 'plan' values")
    ax.set_ylabel("rows")
    ax.set_ylim(0, 1050)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save(fig, "m03/pandas_plan_spellings")


def unit_errors(raw):
    df = raw.copy()
    iso = df["created_at"].str.contains("-", regex=False)
    parsed = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    parsed[iso] = pd.to_datetime(df.loc[iso, "created_at"], format="%Y-%m-%d %H:%M:%S")
    parsed[~iso] = pd.to_datetime(df.loc[~iso, "created_at"], format="%d/%m/%Y %H:%M")
    df["created_at"] = parsed
    df = df.drop_duplicates().drop_duplicates(subset="ticket_id", keep="first")   # the test runs after dedup
    typical = df.groupby("priority")["resolution_hours"].transform("median")
    flagged = df["resolution_hours"] > UNIT_ERROR_RATIO * typical
    print(f"unit-error rule: rows over {UNIT_ERROR_RATIO:.0f}x their priority's median = {int(flagged.sum())}")

    order = ["low", "normal", "high", "urgent"]
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    # deterministic jitter: within each priority, spread the points around the group's x position
    xs = pd.Series(0.0, index=df.index)
    for i, p in enumerate(order):
        sub = df.loc[(df["priority"] == p) & ~flagged, "resolution_hours"].sort_values()
        n = len(sub)
        offsets = [(k - (n - 1) / 2) / n * 0.5 for k in range(n)]
        xs.loc[sub.index] = i + pd.Series(offsets, index=sub.index)
    base = df[~flagged]
    ax.scatter(xs.loc[base.index], base["resolution_hours"], s=16, color=PALETTE[0], alpha=0.55,
               linewidths=0, label="other tickets")
    bad = df[flagged]
    ax.scatter([order.index(p) for p in bad["priority"]], bad["resolution_hours"], s=64, facecolors="none",
               edgecolors=PALETTE[3], linewidths=1.6, label=f"flagged: > {UNIT_ERROR_RATIO:.0f}x the median ({int(flagged.sum())})")
    rng = {p: i for i, p in enumerate(order)}
    med = df.groupby("priority")["resolution_hours"].median()
    for p, x in rng.items():
        ax.plot([x - 0.28, x + 0.28], [med[p], med[p]], color="0.25", linewidth=1.2, linestyle="--")
        ax.text(x + 0.3, med[p], f"median {med[p]:.0f} h", fontsize=8.5, va="center", color="0.25")
    ax.set_yscale("log")
    ax.set_yticks([1, 3, 10, 30, 100, 300, 1000, 3000])
    ax.set_yticklabels(["1", "3", "10", "30", "100", "300", "1000", "3000"])
    ax.set_xticks(range(len(order)), order)
    ax.set_xlabel("priority")
    ax.set_ylabel("resolution time (hours, log scale)")
    ax.set_title("Unit errors separate cleanly from their priority's median (10x rule)")
    ax.legend(loc="lower center", fontsize=8.5, ncols=2)
    fig.tight_layout()
    save(fig, "m03/pandas_unit_errors")


def main():
    raw = load_raw()
    plan_spellings(raw)
    unit_errors(raw)


if __name__ == "__main__":
    main()
