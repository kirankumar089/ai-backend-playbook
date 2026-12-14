import runpy
from pathlib import Path
ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "sx_supply.py"))
assert ns["EVENTS"] == ["unpickled marker"]
assert ns["refuses"](ns["ops"], ns["imports"])
print("exercise checks passed")
