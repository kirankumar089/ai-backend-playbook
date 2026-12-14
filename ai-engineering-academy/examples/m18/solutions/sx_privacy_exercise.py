from pathlib import Path
import runpy
ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "sx_privacy.py"))
assert ns["TP"] == 12 and ns["FP"] == 0 and ns["FN"] == 4
assert ns["redact"]("Alice called").find("Alice") >= 0
print("exercise checks passed")
