from pathlib import Path
import subprocess
import sys

run = subprocess.run([sys.executable, 'streaming_disconnect.py'], cwd=Path(__file__).resolve().parent,
                     capture_output=True, text=True, check=True)
assert 'route generator outcome: cancelled' in run.stdout
assert 'uvicorn stopped before exit: True' in run.stdout
print('stream disconnect: cancelled upstream generator; server stopped')
