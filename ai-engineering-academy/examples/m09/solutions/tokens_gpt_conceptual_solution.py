"""Reference solution: estimate a small weight file and verify a tensor round trip."""
import numpy as np
from pathlib import Path
from safetensors.numpy import load_file, save_file
ROOT = Path(__file__).resolve().parents[3]


def main():
    path = ROOT / "examples" / "m09" / "out" / "tokens_solution.safetensors"
    tensor = np.array([1.0, -2.0, 0.5], dtype=np.float32)
    save_file({"w": tensor}, str(path))
    got = load_file(str(path))["w"]
    print(f"three float32 values need {tensor.size * tensor.itemsize} payload bytes before the file header")
    print(f"saved file bytes: {path.stat().st_size}; values preserved: {bool(np.array_equal(tensor, got))}")


if __name__ == "__main__":
    main()
