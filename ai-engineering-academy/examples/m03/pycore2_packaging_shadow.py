"""
Module 3, lesson "Dependencies, packaging and project layout" - the flat-layout
import-shadowing bug, demonstrated, and why the src layout fixes it.

    python pycore2_packaging_shadow.py

It builds two tiny projects in a temp folder (nothing outside it is touched):
  FLAT layout:   myproj/meridian_core/__init__.py   (package at the top level)
  SRC  layout:   myproj/src/meridian_core/__init__.py

and a fake "installed" copy in a fake site-packages folder, then runs the SAME
one-line import from different places and prints which copy answered. The
packages carry literal SOURCE labels, so the output is identical on every
machine - no absolute paths are printed.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# reuse the env helper from the paths demo rather than duplicating it
from pycore2_packaging_paths import clean_env


def make_package(dest, source_label):
    pkg = dest / "meridian_core"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        f'SOURCE = "{source_label}"\n'
        '__version__ = "0.1.0"\n',
        encoding="utf-8")


def run_import(cwd, extra_env, note):
    env = clean_env(**extra_env)
    r = subprocess.run([sys.executable, "-B", "-c", "import meridian_core; "
                        "print('import meridian_core ->', meridian_core.SOURCE)"],
                       cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        line = r.stderr.strip().splitlines()[-1] if r.stderr else "(no output)"
        print(f"   {note}")
        print(f"       import FAILED: {line}")
    else:
        print(f"   {note}")
        print(f"       {r.stdout.strip()}")


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)

        # --- a FLAT project: the package sits at the top level ----------------
        flat = tmp / "flatproj"
        make_package(flat, "source-dir-copy (flat layout, straight from the source tree)")

        # --- a SRC project: the package sits one level down, under src/ -------
        srcproj = tmp / "srcproj"
        make_package(srcproj / "src", "source-dir-copy (src layout, via PYTHONPATH or install)")

        # --- a fake "installed" copy, as pip would put in site-packages --------
        installed = tmp / "fake-site-packages"
        make_package(installed, "installed-copy (as pip puts in site-packages)")

        print("A. flat layout: the project's own folder can shadow the installed package")
        print("   running the import from the project root, WITH the installed copy on the path:")
        run_import(flat, {"PYTHONPATH": str(installed)},
                   "cwd = project root, installed copy also importable")
        print("   running the same import from an unrelated folder:")
        run_import(tmp, {"PYTHONPATH": str(installed)},
                   "cwd = unrelated folder, installed copy importable")
        print("   -> TWO different behaviours for one project. Running from the project")
        print("      root always wins with the source tree, because sys.path[0] is the")
        print("      script's folder and it is searched FIRST. Your tests may pass against")
        print("      the source tree while production runs the installed copy.")

        print()
        print("B. src layout: the accident becomes impossible")
        run_import(srcproj, {}, "cwd = project root, nothing installed, no PYTHONPATH")
        print("   -> the import FAILS from the project root: the source tree is not on the")
        print("      path, so there is no accidental shadowing. You must say where to")
        print("      import from (install it, or PYTHONPATH=src) - explicit, not accidental.")
        run_import(srcproj, {"PYTHONPATH": str(srcproj / "src")},
                   "cwd = project root, PYTHONPATH points at src/")
        print("   -> with the source tree explicitly on the path (or after a real")
        print("      `pip install -e .`), the import works and there is only ONE copy.")

        print()
        print("C. the same trap with a stray module (not a package)")
        (tmp / "stray").mkdir()
        (tmp / "stray" / "json.py").write_text('raise SystemExit("stray json.py won")\n',
                                              encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", "-c", "import json; print('json ok')"],
                           cwd=tmp / "stray", env=clean_env(),
                           capture_output=True, text=True, timeout=60)
        print(f"   a file named json.py next to your script: exit code {r.returncode},"
              f" stderr: {r.stderr.strip()}")
        print("   -> sys.path[0] (the script's own folder) beats the standard library.")
        print("      Name a module after a stdlib module in your project folder and you")
        print("      shadow the stdlib. src layouts avoid this by keeping src/ off the path.")


if __name__ == "__main__":
    main()
