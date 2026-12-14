"""Group metrics and the selection-rate ratio under a new threshold choice."""
import runpy
from pathlib import Path

ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "sx_fairness.py"))
assert abs(ns["base"]["ratio"] - 0.50) < 1e-9
assert abs(ns["equalized"]["ratio"] - 1.00) < 1e-9
novel = ns["report"]([1] * 6 + [1, 0, 0, 0, 0, 0])     # a new decision: select all of group A
for g in ("A", "B"):
    x = novel[g]
    print(g, "selection", f"{x['selected']}/{x['n']}", "precision", f"{x['precision']:.2f}", "recall", f"{x['recall']:.2f}")
print("B/A selection-rate ratio:", f"{novel['ratio']:.2f}")
assert novel["ratio"] < ns["base"]["ratio"]
print("fairness check: 0.50 -> 1.00 by decision; the new choice trades precision for recall")
