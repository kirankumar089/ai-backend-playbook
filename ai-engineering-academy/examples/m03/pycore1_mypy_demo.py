"""A real type error passed to mypy; Python itself would run this expression."""
import subprocess
import sys


COMMAND = [sys.executable, "-m", "mypy", "--no-incremental", "--hide-error-context", "--no-pretty", "--follow-imports=skip", "pycore1_mypy_bad_example.py"]
result = subprocess.run(COMMAND, capture_output=True, text=True, encoding="utf-8")
print("mypy exit code:", result.returncode)
print(result.stdout.rstrip())
if result.stderr.strip():
    print(result.stderr.rstrip())
