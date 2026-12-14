"""Interview exercise 3: a path-containment check for a file-reading tool: resolve the
requested path and refuse anything that is no longer inside the allowed root."""
import tempfile
from pathlib import Path

ROOT = Path(tempfile.mkdtemp(prefix="ex3-")) / "notes"
ROOT.mkdir()
(ROOT / "app.md").write_text("meeting notes", encoding="utf-8")
(ROOT.parent / "secret.txt").write_text("salary data", encoding="utf-8")


def contained(root, name):
    return (Path(root) / name).resolve().is_relative_to(Path(root).resolve())


print("honest name        :", contained(ROOT, "app.md"))
print("traversal attack   :", contained(ROOT, "../secret.txt"))
print("sneaky but inside  :", contained(ROOT, "sub/../../notes/app.md"))
assert contained(ROOT, "app.md") and not contained(ROOT, "../secret.txt")
