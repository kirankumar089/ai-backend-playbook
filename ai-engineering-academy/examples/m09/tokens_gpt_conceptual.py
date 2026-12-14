"""Store a tiny named tensor with safetensors, reload it, and budget a weight file."""
import numpy as np
from pathlib import Path
from safetensors.numpy import load_file, save_file

ROOT = Path(__file__).resolve().parents[2]


def main():
    path = ROOT / "examples" / "m09" / "out" / "tokens_weights.safetensors"
    path.parent.mkdir(parents=True, exist_ok=True)
    weights = np.array([[0.25, -1.5, 2.0], [3.25, 0.0, -0.5]], dtype=np.float32)
    save_file({"projection": weights}, str(path))
    loaded = load_file(str(path))["projection"]
    raw_bytes = path.stat().st_size
    tensor_bytes = weights.size * weights.itemsize
    print(f"tensor shape: {weights.shape}; values: {weights.ravel().tolist()}")
    print(f"float32 tensor payload arithmetic: {weights.size} values * {weights.itemsize} bytes = {tensor_bytes} bytes")
    print(f"safetensors file on disk: {raw_bytes} bytes (includes a small metadata header)")
    print(f"round trip identical: {bool(np.array_equal(weights, loaded))}")
    print("context-window demonstration: a fixed input budget must cover system instructions + conversation + current question.")


if __name__ == "__main__":
    main()
