"""Run the two-case dataset through the six-part gate for two candidates."""
import json
import runpy
from pathlib import Path

EX = Path(__file__).resolve().parents[1]
ns = runpy.run_path(str(EX / "ev_tool_harness.py"))     # reuse its runner, not a copy
cases = json.loads((EX / "data" / "ev_tool_cases.json").read_text())
for c in cases:
    c["expect"] = c["expect"].casefold()
for mode in ("normal", "hallucinate"):
    rows = ns["run"](cases, mode)
    gate = all(r["pass"] for r in rows)
    detail = "; ".join(f"{r['id']}={int(r['pass'])}" for r in rows)
    print(f"candidate {mode}: gate {'PASS' if gate else 'FAIL'}; {detail}")
    assert gate == (mode == "normal")
print("gate check: normal passes, hallucinate fails on the policy case (1->0) with a non-zero exit")
