from pathlib import Path
import runpy
script = Path(__file__).resolve().parents[1] / "sx_redteam.py"
ns = runpy.run_path(str(script))
assert ns["before"] == len(ns["CASES"])
assert ns["after"] == 0
assert ns["T"].validate_args("issue_refund", {"ticket_id": "T-00001", "amount": "100"}) is not None
print("exercise checks passed")
