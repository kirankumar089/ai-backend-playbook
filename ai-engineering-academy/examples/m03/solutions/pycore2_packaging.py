"""
Module 3, lesson "Dependencies, packaging and project layout" - reference solution.

    python solutions/pycore2_packaging.py      (run from examples/m03)

The exercise: build a tiny but complete package from scratch - src layout,
pyproject.toml, one module, one test - and prove the three behaviours the lesson
taught, all WITHOUT installing anything (a temp folder is used; nothing outside
it is touched):

  part 1: the tree is created (pyproject.toml, src/demo_stats/, tests/);
  part 2: from the project root, `import demo_stats` FAILS (src layout: the
          source tree is not importable by accident);
  part 3: with PYTHONPATH=src the import works and pytest passes (3 tests);
  part 4: pip never ran: this is the developer's PYTHONPATH shortcut; the real
          thing is `pip install -e .` (shown in the lesson from the author's venv).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/m03
from pycore2_packaging_paths import clean_env                  # noqa: E402

PYPROJECT = """[project]
name = "demo-stats"
version = "0.1.0"
description = "the packaging exercise's tiny package"
requires-python = ">=3.11"
dependencies = []

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
"""

INIT = '"""demo_stats: the exercise package."""\nfrom .stats import mean, total\n\n__version__ = "0.1.0"\n'

STATS = '''"""Two tiny functions, so the tests have something to check."""
def total(values):
    """Sum of the values (an empty list sums to 0)."""
    return sum(values)


def mean(values):
    """Mean of a non-empty list; raises ValueError on an empty one."""
    if not values:
        raise ValueError("mean() of an empty list is undefined")
    return total(values) / len(values)
'''

TESTS = '''"""Tests for demo_stats. Run: python -m pytest tests -q (with the import working)."""
import pytest
from demo_stats import mean, total


def test_total():
    assert total([1, 2, 3]) == 6
    assert total([]) == 0


def test_mean():
    assert mean([2, 4]) == 3.0


def test_mean_of_empty_raises():
    with pytest.raises(ValueError):
        mean([])
'''


def run(cmd, cwd, extra_env):
    return subprocess.run([sys.executable, "-B"] + cmd, cwd=cwd,
                          env=clean_env(**extra_env), capture_output=True,
                          text=True, timeout=300)


def main():
    with tempfile.TemporaryDirectory() as d:
        proj = Path(d) / "demo_stats_pkg"
        pkg = proj / "src" / "demo_stats"
        tests = proj / "tests"
        pkg.mkdir(parents=True)
        tests.mkdir(parents=True)
        (proj / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
        (pkg / "__init__.py").write_text(INIT, encoding="utf-8")
        (pkg / "stats.py").write_text(STATS, encoding="utf-8")
        (tests / "test_stats.py").write_text(TESTS, encoding="utf-8")
        print("part 1: package tree created (all inside a temp folder):")
        for line in ("pyproject.toml",
                     "src/demo_stats/__init__.py",
                     "src/demo_stats/stats.py",
                     "tests/test_stats.py"):
            print(f"    {line}")

        print()
        print("part 2: from the project root, before any install:")
        r = run(["-c", "import demo_stats; print('imported', demo_stats.__version__)"], proj, {})
        print(f"    import demo_stats -> exit {r.returncode}:"
              f" {r.stderr.strip().splitlines()[-1]}")
        r = run(["-c", "import demo_stats; print('imported', demo_stats.__version__)"],
                proj, {"PYTHONPATH": str(proj / "src")})
        print(f"    same import with PYTHONPATH=src -> exit {r.returncode}:"
              f" {r.stdout.strip()}")

        print()
        print("part 3: pytest, with the import made to work:")
        args = ["-m", "pytest", "tests", "-q", "--no-header", "--color=no",
                "-p", "no:cacheprovider"]
        r = run(args, proj, {})
        import re
        last = re.sub(r" in \d+(\.\d+)?s", "",
                      (r.stderr + r.stdout).strip().splitlines()[-1])
        print(f"    without PYTHONPATH -> exit {r.returncode}: {last}")
        r = run(args, proj, {"PYTHONPATH": str(proj / "src")})
        last = (r.stdout + r.stderr).strip().splitlines()[-1]
        import re
        print(f"    with PYTHONPATH=src -> exit {r.returncode}:"
              f" {re.sub(r' in \d+(\.\d+)?s', '', last)}")

        print()
        print("part 4: nothing was installed and nothing left the temp folder:")
        print("    PYTHONPATH=src is the zero-install shortcut; the durable version")
        print("    is `pip install -e .` (the editable install shown in the lesson),")
        print("    which puts a .pth file into site-packages that points at src/,")
        print("    so the import works everywhere with no PYTHONPATH at all.")


if __name__ == "__main__":
    main()
