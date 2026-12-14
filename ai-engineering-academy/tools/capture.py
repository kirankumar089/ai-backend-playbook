#!/usr/bin/env python3
"""
Run the lesson example scripts and store their real output, so lessons quote files instead of pasted text.

    python tools/capture.py            run every capture and (re)write examples/<dir>/out/<name>.txt and .json
    python tools/capture.py --check    re-run every capture and fail if any output differs from the stored one
    python tools/capture.py m03/numpy_speed ...   only these

Each capture records the interpreter and the versions of the third-party packages the script imports, so a lesson's
"where did this output come from" note is generated, not typed. Outputs must be pure ASCII: a Windows console or a
redirected file using a legacy code page cannot print arbitrary Unicode, and the examples have to run there too.

Timing-dependent scripts (anything that prints seconds) are marked timing=True: --check only verifies that they still
run and print the same number of lines, because their numbers legitimately differ from run to run.
"""
import json
import os
import platform
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# id = "<example dir>/<name>"; cmd is relative to examples/<dir>/; timing=True for scripts that print measured time
CAPTURES = []


def add(cid, cmd=None, timing=False, stdin=None, env=None, expect_exit=0, py="default"):
    d, name = cid.split("/")
    CAPTURES.append(dict(id=cid, dir=d, name=name, cmd=cmd or [f"{name}.py"], timing=timing, stdin=stdin, env=env or {}, expect_exit=expect_exit, py=py))


def load_manifest():
    for mf in sorted((ROOT / "tools" / "captures").glob("*.py")):          # one file per module or author: nobody edits a shared list
        exec(compile(mf.read_text(encoding="utf-8"), str(mf), "exec"), {"add": add})


def pkg_versions(script, python):
    """Third-party packages the script (or the local modules it imports) imports, with the versions installed for `python`."""
    import ast
    seen, names = set(), set()

    def scan(path):
        if path in seen or not path.exists():
            return
        seen.add(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else ([n.module] if isinstance(n, ast.ImportFrom) and n.module and n.level == 0 else [])
            for m in mods:
                top = m.split(".")[0]
                local = path.parent / f"{top}.py"
                if local.exists():
                    scan(local)
                else:
                    names.add(top)
    scan(script)
    alias = {"sklearn": "scikit-learn", "PIL": "pillow", "yaml": "pyyaml"}
    want = [alias.get(t, t) for t in sorted(names) if t not in sys.stdlib_module_names]
    code = ("import importlib.metadata as m, json, sys\nout = {}\nfor n in json.loads(sys.argv[1]):\n    try: out[n] = m.version(n)\n"
            "    except m.PackageNotFoundError: pass\nprint(json.dumps(out))")
    r = subprocess.run([python, "-c", code, json.dumps(want)], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {}


def interpreter(c):
    """py="default" uses the interpreter running this tool. py="torch" (or any other name) uses $CAPTURE_PYTHON_<NAME> if set,
    so a capture that needs PyTorch can run in an environment that has it while the rest run in the phase-1 environment."""
    if c["py"] == "default":
        return sys.executable
    return os.environ.get("CAPTURE_PYTHON_" + c["py"].upper()) or sys.executable


def run_one(c):
    cwd = ROOT / "examples" / c["dir"]
    # run the way a learner runs it: `python script.py` from the example folder (no -I, which would hide the folder from imports)
    cmd = [interpreter(c), "-B"] + c["cmd"]
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8", **c["env"])
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600, input=c["stdin"], env=env, encoding="utf-8")
    text = r.stdout + (("\n[stderr]\n" + r.stderr) if r.stderr.strip() else "")
    return r.returncode, text.replace("\r\n", "\n").rstrip("\n") + "\n"


def main():
    load_manifest()
    check = "--check" in sys.argv
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo = [c for c in CAPTURES if not wanted or c["id"] in wanted or c["id"].split("/")[0] in wanted]
    bad = 0
    for c in todo:
        out_dir = ROOT / "examples" / c["dir"] / "out"
        out_dir.mkdir(exist_ok=True)
        txt, meta = out_dir / f'{c["name"]}.txt', out_dir / f'{c["name"]}.json'
        code, text = run_one(c)
        problems = []
        if code != c["expect_exit"]:
            problems.append(f'exit code {code}, expected {c["expect_exit"]}')
        if not text.isascii():
            bad_chars = sorted({ch for ch in text if ord(ch) > 127})
            problems.append(f"non-ASCII output {bad_chars[:6]}")
        if check:
            if not txt.exists():
                problems.append("no stored output")
            elif c["timing"]:
                if len(text.splitlines()) != len(txt.read_text(encoding="utf-8").splitlines()):
                    problems.append("line count differs from stored output")
            elif text != txt.read_text(encoding="utf-8"):
                problems.append("output differs from stored output")
        else:
            txt.write_text(text, encoding="utf-8", newline="\n")
            script = ROOT / "examples" / c["dir"] / next((x for x in c["cmd"] if x.endswith(".py")), c["cmd"][0])
            m = dict(python=subprocess.run([interpreter(c), "-c", "import platform; print(platform.python_version())"], capture_output=True, text=True).stdout.strip(), platform=f"{platform.system()} {platform.machine()}", captured=date.today().isoformat(),
                     packages=pkg_versions(script, interpreter(c)) if script.suffix == ".py" else {}, timing=c["timing"], cmd=" ".join(["python"] + c["cmd"]))
            meta.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        status = "ok  " if not problems else "FAIL"
        bad += bool(problems)
        print(f'{status} {c["id"]:<34} {len(text.splitlines()):>3} lines{"  (timing)" if c["timing"] else ""}' + (f'   <- {"; ".join(problems)}' if problems else ""))
        if problems and code != c["expect_exit"]:
            print("      " + text.strip().splitlines()[-1][:200])
    print(f"\n{len(todo) - bad}/{len(todo)} captures {'verified' if check else 'written'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
