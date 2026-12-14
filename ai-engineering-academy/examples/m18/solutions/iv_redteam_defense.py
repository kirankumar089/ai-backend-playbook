"""Re-run the red-team matrix and verify every control count."""
import runpy
from pathlib import Path

ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "sx_redteam.py"))
assert ns["before"] == 8 and ns["after"] == 0
assert ns["label_only"] == 1 and ns["cap_only"] == 0 and ns["approval_only"] == 0
print("defense matrix confirmed: unprotected 8/8, defended 0/8")
print("label alone leaks 1 refund; cap-only 0/8; approval-only 0/8")
print("allow-list, cap and approval each stop the side effect; labelling does not")
