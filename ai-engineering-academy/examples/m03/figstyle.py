"""
Shared matplotlib setup for the lesson figures, so every figure in the academy looks like it belongs to the same course.

    from figstyle import setup, save
    setup()
    fig, ax = plt.subplots(...)
    save(fig, "m03/penguins_scatter")          # writes assets/img/m03/penguins_scatter.png

Choices, and why:
  * non-interactive 'Agg' backend: figures are written to files, so no window is needed (works on a server, in CI, over ssh)
  * white background and dark text: the page shows figures on a white card in both light and dark themes
  * seaborn's "colorblind" palette, which seaborn documents as a palette for readers who do not see all colours alike
  * never rely on colour alone: use markers and line styles too (the lessons do)
  * fixed figure size and dpi so a figure is the same bytes every run on the same library versions
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import seaborn as sns             # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PALETTE = sns.color_palette("colorblind")
MARKERS = ["o", "s", "^", "D", "v", "P"]
LINESTYLES = ["-", "--", "-.", ":"]


def setup():
    sns.set_theme(style="whitegrid", palette="colorblind", font_scale=1.0)
    plt.rcParams.update({
        "figure.figsize": (7.2, 4.2), "figure.dpi": 110, "savefig.dpi": 110, "savefig.bbox": "tight",
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 10.5, "legend.frameon": True, "legend.fontsize": 9.5,
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "svg.hashsalt": "academy", "path.simplify": False,
    })


def save(fig, name):
    """Write assets/img/<name>.png and close the figure. name looks like 'm03/penguins_scatter'."""
    out = ROOT / "assets" / "img" / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="png", metadata={"Software": None})
    plt.close(fig)
    return out
