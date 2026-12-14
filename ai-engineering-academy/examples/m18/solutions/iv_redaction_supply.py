"""The redaction boundary and the pickle allow-list, both from their lesson scripts."""
import runpy
from pathlib import Path

EX = Path(__file__).resolve().parents[1]
ns = runpy.run_path(str(EX / "sx_privacy.py"))
assert ns["TP"] == 12 and ns["FP"] == 0 and ns["FN"] == 4
assert abs(ns["recall"] - 0.75) < 1e-9
assert not ns["detected"]("Customer Alice called")
print("redaction check: precision 1.00 recall 0.75; a plain name is missed")
sup = runpy.run_path(str(EX / "sx_supply.py"))
assert sup["refuses"](sup["ops"], sup["imports"])
safe_ops = ["SHORT_BINUNICODE", "MEMOIZE"]
assert not sup["refuses"](safe_ops, [("builtins", "list")])
print("supply check: allow-list refuses the payload opcodes, accepts plain data opcodes")
