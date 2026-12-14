from pathlib import Path
import subprocess
import sys
here = Path(__file__).resolve().parent
run = subprocess.run([sys.executable, 'errors_gameday.py'], cwd=here.parent, capture_output=True, text=True, check=True)
assert 'planned=12.0 s vs 9.6 s remaining' in run.stdout
assert 'slow model (cannot fit 10 s)' in run.stdout
print('deadline symptom: 12.0s planned exceeds 9.6s remaining; call refused')
