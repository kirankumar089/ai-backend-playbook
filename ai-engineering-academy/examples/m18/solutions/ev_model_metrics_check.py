"""Run the golden-set example and assert its intended regression is detected."""
from pathlib import Path
import subprocess, sys
script=Path(__file__).resolve().parents[1]/"ev_model_metrics.py"
r=subprocess.run([sys.executable,str(script)],capture_output=True,text=True)
assert r.returncode==1
assert "exact_match=0" in r.stdout and "overlap_f1=0.800" in r.stdout
assert "review diff: 5 regressions" in r.stdout and "v1 PASS; v2 FAIL" in r.stdout
print("exercise check: metric arithmetic and deliberate regression verified")
