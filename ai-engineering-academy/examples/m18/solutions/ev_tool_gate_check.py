"""Validate that the tiny harness produces a blocking CI failure."""
from pathlib import Path
import subprocess,sys
script=Path(__file__).resolve().parents[1]/"ev_tool_harness.py"
r=subprocess.run([sys.executable,str(script)],capture_output=True,text=True)
assert r.returncode==1 and "CI gate: FAIL (exit 1)" in r.stdout
assert 'comparison policy: 1->0' in r.stdout
assert r.stdout.count("comparison policy:")==1 and "comparison ticket:" not in r.stdout
print("exercise check: regression report and non-zero CI exit verified")
