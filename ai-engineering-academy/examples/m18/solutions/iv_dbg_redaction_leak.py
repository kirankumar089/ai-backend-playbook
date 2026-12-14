"""Symptom: the redaction report says recall 0.75, yet a customer name reaches the log."""
import runpy
from pathlib import Path

ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "sx_privacy.py"))
leaky = "Customer Alice called about ticket T-00001"
out = ns["redact"](leaky)
print("redacted:", out)
print("name leaked:", "Alice" in out)
print("symptom: the ticket id is masked, the name is not; recall 0.75 hides the miss")
print("fix: minimise collection first; pattern redaction is a backstop, not the boundary")
