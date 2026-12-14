import runpy
from pathlib import Path
ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "sx_fairness.py"))
assert ns["base"]["ratio"] == 0.5
assert ns["equalized"]["ratio"] == 1.0
assert ns["equalized"]["B"]["recall"] > ns["base"]["B"]["recall"]
print("exercise checks passed")
