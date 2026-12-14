from pathlib import Path
import subprocess
import sys
here = Path(__file__).resolve().parent
run = subprocess.run([sys.executable, 'auth_tokens_demo.py'], cwd=here.parent, capture_output=True, text=True, check=True)
assert 'acme-refunds' in run.stdout
assert 'acme-support' in run.stdout
print('unsafe retrieval symptom: 2 foreign-tenant hits in top 3')
