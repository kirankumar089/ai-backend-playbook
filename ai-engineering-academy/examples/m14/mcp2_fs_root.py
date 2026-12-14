"""mcp2_fs_root: a file-reading tool jailed under one allowed root.

The attack: a filename argument containing "../" escapes the intended directory and
reads a file outside it. The fix: resolve the path and refuse anything that is not
STILL INSIDE the allowed root. Offline: the tool builds its own small directory tree
in a temporary directory. Run from examples/m14."""
import tempfile
from pathlib import Path

ROOT = Path(tempfile.mkdtemp(prefix="mcp2fs-")) / "notes"
OUTSIDE = ROOT.parent / "secret.txt"
ROOT.mkdir()
OUTSIDE.write_text("salary data for everyone", encoding="utf-8")
(ROOT / "app.md").write_text("meeting notes, nothing secret", encoding="utf-8")

def read_vulnerable(name):  # BAD: the argument is joined, then trusted
    path = ROOT / name
    return path.read_text(encoding="utf-8")


def read_safe(name):  # GOOD: resolve, then require containment
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError("refusing to read %r: it resolves outside the allowed root" % name)
    return path.read_text(encoding="utf-8")


print("allowed root : .../<temp>/notes")
print("outside file : .../<temp>/secret.txt")
print("honest name  :", read_safe("app.md"))
print("attack name  : ../secret.txt")
try:
    print("vulnerable   :", read_vulnerable("../secret.txt"))
except Exception as e:
    print("vulnerable   : raised %s: %s" % (type(e).__name__, e))
try:
    print("safe         :", read_safe("../secret.txt"))
except Exception as e:
    print("safe         : refused (%s)" % e)
print("safe, tricky : %s" % read_safe("sub/../../notes/app.md"))
