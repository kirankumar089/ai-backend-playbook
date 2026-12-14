"""
Module 3, lesson "Dependencies, packaging and project layout" - where imports come from.

    python pycore2_packaging_paths.py

Sections:
  A. sys.path: the ordered list Python searches when you write `import x`.
     Every entry is printed as a short label (no machine-specific absolute paths).
  B. find_spec: ask Python WHERE a name would come from, before importing it.
  C. `if __name__ == "__main__"`: the same file run, run with -m, and imported.

The searchable order is the whole lesson's mechanism: the FIRST entry that has the
name wins, which is exactly how the flat-layout shadowing bug in
pycore2_packaging_shadow.py happens.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # the academy root (examples/m03 -> .. -> .)
PKG = HERE / "pycore2_pkg"


def clean_env(**extra):
    """A copy of this process's environment with PYTHONPATH removed, plus `extra`."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update(extra)
    return env


def label(entry):
    """A stable, machine-independent label for one sys.path entry."""
    if entry == "":
        return "(the current folder)"
    p = Path(entry)
    try:
        rel = p.relative_to(ROOT)
        return f"{rel}  (inside this course folder)"
    except ValueError:
        pass
    s = str(p).replace("\\", "/")
    if "site-packages" in s:                     # checked first: site-packages paths
        return "site-packages: where pip installs packages into THIS interpreter"
    if s.endswith(".zip"):
        return "the standard library zip"
    if s.rstrip("/").endswith("lib-dynload"):
        return "the standard library's compiled modules"
    if "/lib/python3" in s or "/lib/python313" in s:
        return "the standard library folder"
    return "/".join(p.parts[-2:])          # anything else: last two folder names only


def demo_sys_path():
    print("A. sys.path: the search order for every import")
    print("   Python takes the FIRST entry that contains the name - order is the rule.")
    for i, entry in enumerate(sys.path):
        print(f"   [{i}] {label(entry)}")


def demo_find_spec():
    print()
    print("B. find_spec: ask where an import would come from, without importing")
    for name in ("json", "meridian_core"):
        spec = importlib.util.find_spec(name)
        if spec is None:
            print(f"   find_spec({name!r}) -> None  (no entry of sys.path has it)")
        else:
            origin = Path(spec.origin)
            try:
                print(f"   find_spec({name!r}) -> {origin.relative_to(ROOT)}")
            except ValueError:
                print(f"   find_spec({name!r}) -> {origin.name}  (in the standard library)")
    print()
    print("   meridian_core is the real package in examples/m03/pycore2_pkg.")
    print("   It is NOT installed into this interpreter, so Python cannot find it.")
    src = PKG / "src"
    sys.path.append(str(src))              # what PYTHONPATH=<pkg>/src does to a new process
    spec = importlib.util.find_spec("meridian_core")
    print(f"   after appending {src.relative_to(ROOT)} to sys.path:")
    print(f"   find_spec(meridian_core) -> {Path(spec.origin).relative_to(ROOT)}")
    sys.path.pop()
    spec = importlib.util.find_spec("meridian_core")
    print(f"   after removing that entry again -> {spec}  (the search order decides)")


def demo_name_main():
    print()
    print("C. __name__: the same file, three ways")
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "check_name.py").write_text('print(f"__name__ is {__name__!r}")\n',
                                           encoding="utf-8")
        for title, cmd in (("run directly        ", [sys.executable, "-B", "check_name.py"]),
                           ("run with -m         ", [sys.executable, "-B", "-m", "check_name"]),
                           ("import it           ", [sys.executable, "-B", "-c", "import check_name"])):
            r = subprocess.run(cmd, cwd=tmp, env=clean_env(),
                              capture_output=True, text=True, timeout=60)
            print(f"   {title} {r.stdout.strip()}")
    print("   Direct run and -m both set __name__ to '__main__'; only a plain import")
    print("   keeps the module's own name. That is why the `if __name__ == \"__main__\"`")
    print("   guard runs a file's main work when you RUN it but not when you IMPORT it.")


def main():
    demo_sys_path()
    demo_find_spec()
    demo_name_main()


if __name__ == "__main__":
    main()
