"""Compare tiny block-scaled integer quantisers with float weights; this is not a model benchmark."""
import numpy as np


def quantize_int8(values):
    scale = float(np.max(np.abs(values)) / 127.0)
    q = np.rint(values / scale).clip(-127, 127).astype(np.int8)
    return q.astype(np.float32) * scale, scale


def quantize_int4_blocks(values, block_size=4):
    restored = np.empty_like(values, dtype=np.float32)
    scales = []
    for start in range(0, len(values), block_size):
        block = values[start:start + block_size]
        scale = float(np.max(np.abs(block)) / 7.0) if np.max(np.abs(block)) else 1.0
        q = np.rint(block / scale).clip(-7, 7)
        restored[start:start + len(block)] = q * scale
        scales.append(scale)
    return restored, scales


def show(name, values):
    restored8, scale8 = quantize_int8(values)
    restored4, scales4 = quantize_int4_blocks(values)
    err8 = np.abs(values - restored8)
    err4 = np.abs(values - restored4)
    print(f"{name}: values={values.tolist()}")
    print(f"  int8 absmax scale={scale8:.5f}; restored={restored8.tolist()}; max_abs_error={err8.max():.5f}; rmse={np.sqrt(np.mean(err8 ** 2)):.5f}")
    print(f"  int4 block scales={[round(x, 5) for x in scales4]}; restored={restored4.tolist()}; max_abs_error={err4.max():.5f}; rmse={np.sqrt(np.mean(err4 ** 2)):.5f}")


def main():
    rng = np.random.default_rng(23)
    random_weights = rng.normal(0, 0.5, size=12).astype(np.float32)
    outlier_weights = np.array([0.12, -0.2, 0.18, 0.1, -0.3, 0.25, 0.15, -0.22, 0.12, 0.2, -0.18, 18.0], dtype=np.float32)
    show("seeded random weights", random_weights)
    show("same-scale weights with one large outlier", outlier_weights)
    print("weight-only size arithmetic, decimal GB; actual files add metadata and runtime needs other memory:")
    print("params  fp32_GB  fp16_GB  int8_GB  4bit_floor_GB")
    for billions in (0.1, 0.5, 1, 3, 7, 8, 13, 70):
        vals = [billions * b for b in (4, 2, 1, 0.5)]
        print(f"{billions:g}B  " + "  ".join(f"{v:.2f}" for v in vals))
    print("training rule of thumb: 16 bytes/parameter; 0.1B -> 1.6 GB, before activations")
    usable = 6.0 - 0.8
    print(f"6 GB laptop arithmetic (with 0.8 GB assumed reserved): usable={usable:.1f} GB")
    for billions, fmt in ((3, "fp16"), (3, "4bit"), (7, "4bit")):
        bytes_per = {"fp16": 2.0, "4bit": 0.5}[fmt]
        weight_gb = billions * bytes_per
        print(f"{billions}B {fmt}: weights={weight_gb:.2f} GB; weights-only fits assumption={weight_gb <= usable}")
    print("This is weight-only arithmetic, not a promise that a complete model runs; context and runtime also consume memory.")
    print("These toy errors measure these vectors only; real-model quality change is not demonstrated.")


if __name__ == "__main__":
    main()
