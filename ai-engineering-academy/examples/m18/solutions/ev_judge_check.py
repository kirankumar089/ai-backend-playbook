"""Verify the judge-probe capture exposes the deliberate bias cases."""
from pathlib import Path
import subprocess,sys
script=Path(__file__).resolve().parents[1]/"ev_judge_probe.py"
r=subprocess.run([sys.executable,str(script)],capture_output=True,text=True,check=True)
assert "position_biased: agreement=10/20=0.50 kappa=0.00" in r.stdout
assert "position swap flips=2/4=0.50" in r.stdout
print("exercise check: position and agreement probes verified")
