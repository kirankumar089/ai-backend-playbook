"""
Module 3 REVIEW (m03review) - debugging scenario 3: the flat layout shadows the installed package.

    python solutions/m03review_debug_shadow.py      (run from examples/m03)

THE BUG (taught in m03/packaging-project-layout): a fix was released in
meridian_core 0.2.0 and installed, but the script still behaves as before -
because the project uses a FLAT layout (the package sits at the project root),
and sys.path[0] is the script's own folder, so the LOCAL, STALE copy wins over
site-packages. Tests run from the project root keep passing against the stale
copy and nobody notices.

This script builds two tiny projects in a temp folder (nothing outside it is
touched), puts literal SOURCE labels in each copy, and runs the same import
from different places - so the printed output is identical on every machine.
Deterministic; plain ASCII.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

# reuse the env helper from the lesson's paths demo rather than duplicating it
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # examples/m03
from pycore2_packaging_paths import clean_env                  # noqa: E402


def make_package(dest, source_label, version):
    pkg = dest / "meridian_core"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        f'SOURCE = "{source_label}"\n__version__ = "{version}"\n',
        encoding="utf-8")


def run_import(cwd, extra_env, note):
    env = clean_env(**extra_env)
    r = subprocess.run([sys.executable, "-B", "-c",
                        "import meridian_core; print('meridian_core',"
                        " meridian_core.__version__, '->', meridian_core.SOURCE)"],
                       cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
    line = (r.stdout or r.stderr).strip().splitlines()[-1]
    print(f"   {note}")
    print(f"       {line}")


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)

        # the FLAT project: package at the top level (the stale one, the bug is in it)
        flat = tmp / "flatproj"
        make_package(flat, "local source-tree copy, FLAT layout (stale: bug 12 still here)", "0.1.0")
        # the "installed" 0.2.0, as pip would put in site-packages (the fix)
        installed = tmp / "fake-site-packages"
        make_package(installed, "installed-copy, as pip puts in site-packages (bug 12 fixed)", "0.2.0")
        # the same project rebuilt with a SRC layout
        srcproj = tmp / "srcproj"
        make_package(srcproj / "src", "source-dir copy, SRC layout (one copy, imported explicitly)", "0.2.0")

        print("the symptom: 0.2.0 is installed, the bug report says it is still broken")
        print()
        print("A. flat layout - run the import from the project root:")
        run_import(flat, {"PYTHONPATH": str(installed)},
                   "cwd = project root, installed 0.2.0 also importable")
        print("       <- sys.path[0] is the script's folder and it is searched FIRST:")
        print("          the local stale 0.1.0 shadowed the installed 0.2.0. No error,")
        print("          no warning - just the wrong copy answering.")
        print()
        print("B. the same import from an unrelated folder:")
        run_import(tmp, {"PYTHONPATH": str(installed)},
                   "cwd = unrelated folder, installed 0.2.0 importable")
        print("       <- from anywhere else the import is honest: 0.2.0 answers.")
        print("          One project, two behaviours - the flat layout did it.")
        print()
        print("the diagnosis: check WHICH copy answered before doubting the fix:")
        print("   python -c \"import meridian_core, inspect; print(inspect.getfile(meridian_core))\"")
        print("   if the printed path is your project folder, you are running the")
        print("   source tree, not the installed package.")
        print()
        print("the fix: a src layout - the package sits under src/, which is NOT on the")
        print("path by accident, so only one copy can ever answer:")
        run_import(srcproj, {"PYTHONPATH": str(srcproj / "src")},
                   "cwd = project root, PYTHONPATH=src (or a real pip install)")
        print()
        print("prevention: use a src layout in every project (pyproject.toml with the")
        print("package under src/), install it with pip install -e ., and never name a")
        print("module after a stdlib module (a stray json.py next to your script wins")
        print("against the standard library for the same reason).")


if __name__ == "__main__":
    main()
