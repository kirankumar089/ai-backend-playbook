"""
Module 3, lesson "Dependencies, packaging and project layout" - prove the real
package in examples/m03/pycore2_pkg works WITHOUT installing it anywhere.

    python pycore2_pkg_tests.py      (run from examples/m03)

Nothing is installed and no venv is touched: the package's own src/ folder is
put on the path with PYTHONPATH for the "with" runs, exactly what a developer
does before the package is installable. Two sections:

  A. `python -m meridian_core` (the package's command line), first without the
     package importable (it must fail), then with PYTHONPATH pointing at src/
     against the lesson-4 data files: the strict loader refuses the broken file
     and summarises the clean one.
  B. pytest: the package's own tests, without the package importable (the
     collection must fail - tests import the package), then with PYTHONPATH
     (they must pass).

The script never creates __pycache__ or .pytest_cache: every subprocess runs
python -B and pytest is given -p no:cacheprovider.
"""
import re
import subprocess
import sys
from pathlib import Path

from pycore2_packaging_paths import clean_env   # reuse: PYTHONPATH-stripped env

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PKG = HERE / "pycore2_pkg"
SRC = PKG / "src"

SECONDS_TAIL = re.compile(r" in \d+(\.\d+)?s")   # pytest's timing: machine-dependent


def run(cmd, cwd, extra_env):
    env = clean_env(**extra_env)
    return subprocess.run([sys.executable, "-B"] + cmd, cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=300)


def tail_lines(text, keys):
    """The informative lines of a pytest run, with the timing stripped."""
    out = []
    for line in text.splitlines():
        if any(k in line for k in keys) and line.strip():
            out.append(SECONDS_TAIL.sub("", line.strip()))
    return out


def main():
    print("A. python -m meridian_core: the package's command line")
    r = run(["-m", "meridian_core", "--version"], PKG, {})
    last = r.stderr.strip().splitlines()[-1]
    print(f"   from the package folder, no PYTHONPATH, no install:")
    print(f"   exit code {r.returncode}, stderr: {last.split(': ', 1)[-1]}")
    print()
    print(f"   with PYTHONPATH={SRC.relative_to(ROOT)} (the developer's shortcut):")
    r = run(["-m", "meridian_core", "data/pycore2_tickets.jsonl"], HERE,
            {"PYTHONPATH": str(SRC)})
    print(f"   the BROKEN data file: exit code {r.returncode}, stderr: {r.stderr.strip()}")
    r = run(["-m", "meridian_core", "data/pycore2_tickets_clean.jsonl"], HERE,
            {"PYTHONPATH": str(SRC)})
    print(f"   the CLEAN data file: exit code {r.returncode}")
    print(f"   stderr (the package logs one INFO line): {r.stderr.strip()}")
    print("   stdout:")
    for line in r.stdout.splitlines():
        print(f"   | {line}")
    print("   -> the strict loader aborts on the broken line with its line number,")
    print("      and the CLI prints the summary as sorted, indented JSON.")
    print()
    print("   running the FILE directly instead of -m (the classic mistake):")
    r = run(["src/meridian_core/__main__.py"], PKG, {"PYTHONPATH": str(SRC)})
    err = [ln for ln in r.stderr.strip().splitlines()
           if "Error" in ln or "error" in ln]
    print(f"   exit code {r.returncode}: {err[-1] if err else '(no error line)'}")
    print("   -> as a bare script the file has no parent package, so its relative")
    print("      imports (`from . import ...`) cannot resolve. -m imports the package")
    print("      FIRST and then runs __main__.py inside it - always -m for packages.")

    print()
    print("B. pytest: the package's tests, with and without the import")
    args = ["-m", "pytest", "tests", "-q", "--no-header", "--color=no",
            "-p", "no:cacheprovider"]
    r = run(args, PKG, {})
    print(f"   without the package importable: exit code {r.returncode}")
    for line in tail_lines(r.stderr + r.stdout,
                           ("ModuleNotFoundError", "ERROR tests", "Interrupted")):
        print(f"   | {line}")
    r = run(args, PKG, {"PYTHONPATH": str(SRC)})
    print(f"   with PYTHONPATH=src: exit code {r.returncode}")
    for line in tail_lines(r.stdout + r.stderr, ("passed", "failed", "error")):
        print(f"   | {line}")
    print("   -> importing is a precondition for testing: PYTHONPATH (or a real")
    print("      `pip install -e .`) is what makes the import work before anything")
    print("      is published anywhere.")


if __name__ == "__main__":
    main()
