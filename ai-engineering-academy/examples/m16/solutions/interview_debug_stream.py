from pathlib import Path
import subprocess
import sys
here = Path(__file__).resolve().parent
run = subprocess.run([sys.executable, 'streaming_disconnect.py'], cwd=here.parent, capture_output=True, text=True, check=True)
assert 'reader saw 2 pieces' in run.stdout
assert 'route generator outcome: cancelled' in run.stdout
print('disconnect check: reader left mid-stream and generator cancelled')
