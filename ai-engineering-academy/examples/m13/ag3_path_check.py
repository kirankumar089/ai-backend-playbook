from pathlib import Path
from tempfile import TemporaryDirectory

def safe_path(root, relative):
    target = (root / relative).resolve()
    return target == root or root in target.parents


with TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    assert safe_path(root, "workspace/readme.txt")
    assert not safe_path(root, "../outside.txt")
    print("safe path accepted; traversal path refused")
