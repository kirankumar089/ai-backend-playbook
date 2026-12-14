"""Reference solution: compare quantisation errors and repeatable seed."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "examples" / "m09"))
sys.path.insert(0, str(ROOT / "examples"))
from tokens_quantization import quantize_int8, quantize_int4_blocks
import numpy as np


def main():
    values = np.array([0.1, -0.2, 0.15, 0.3, -0.25, 0.12, 0.2, -0.1], dtype=np.float32)
    for name, restored in (("int8", quantize_int8(values)[0]), ("block int4", quantize_int4_blocks(values)[0])):
        print(f"{name}: max_abs_error={np.max(np.abs(values - restored)):.5f}")


if __name__ == "__main__":
    main()
