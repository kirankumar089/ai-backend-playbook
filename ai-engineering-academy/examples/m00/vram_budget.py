"""
Module 0 - will it fit?  Arithmetic only: no GPU, no packages, no download.

Memory for a model's WEIGHTS is   parameters x bytes per parameter.
Whatever is left must also hold the KV cache (what the model remembers about the text so far, which grows with the length of
the conversation) and runtime overhead. The KV cache depends on the model's architecture, so this script does NOT guess it:
it tells you how much room is left after the weights, and Module 9 derives the KV cache properly.

Usage:   python vram_budget.py                      the table below
         python vram_budget.py 3 4bit              one model: 3 billion parameters at 4 bits
"""
import sys

VRAM_GB = 6.0                       # your RTX 4050 Laptop GPU
RESERVED_GB = 0.8                   # ASSUMPTION: display, driver and runtime overhead. The next lesson shows how to measure yours.
BYTES_PER_PARAM = {"fp32": 4.0, "fp16": 2.0, "bf16": 2.0, "int8": 1.0, "4bit": 0.5}
# "4bit" is a floor: real 4-bit file formats also store scale values, so a real file is somewhat bigger than 0.5 bytes per parameter.
GB = 1e9                            # decimal gigabytes, the unit GPU vendors use. (1 GiB = 1.074 GB.)


def weights_gb(billions, fmt):
    return billions * 1e9 * BYTES_PER_PARAM[fmt] / GB


def headroom_gb(billions, fmt):
    """Usable VRAM left after the weights. Negative: the weights alone do not fit."""
    return VRAM_GB - RESERVED_GB - weights_gb(billions, fmt)


def main():
    usable = VRAM_GB - RESERVED_GB
    if len(sys.argv) == 3:
        b, fmt = float(sys.argv[1]), sys.argv[2]
        w, h = weights_gb(b, fmt), headroom_gb(b, fmt)
        if h < 0:
            print(f"{b:g}B parameters at {fmt}: weights {w:.2f} GB, usable {usable:.1f} GB -> the weights alone do not fit")
        else:
            print(f"{b:g}B parameters at {fmt}: weights {w:.2f} GB, usable {usable:.1f} GB -> {h:.2f} GB left for the KV cache and overhead")
        return
    sizes = [0.1, 0.5, 1, 3, 7, 8, 13, 70]
    print(f"Weights in GB.  Usable VRAM assumed: {VRAM_GB:g} GB - {RESERVED_GB:g} GB reserved = {usable:.1f} GB")
    print(f"{'params':>8}" + "".join(f"{f:>9}" for f in BYTES_PER_PARAM) + f"{'room left at 4bit':>20}{'room left at fp16':>20}")
    for b in sizes:
        cells = "".join(f"{weights_gb(b, f):>9.2f}" for f in BYTES_PER_PARAM)
        def room(fmt):
            h = headroom_gb(b, fmt)
            return f"{h:.2f} GB" if h >= 0 else "no (too big)"
        print(f"{b:>7g}B{cells}{room('4bit'):>20}{room('fp16'):>20}")
    print("\n'Room left' must hold the KV cache, which grows with the length of the conversation. A small number means short contexts only.")
    print("\nTraining needs far more than inference. A rule of thumb for plain fp32 training with the Adam optimiser:")
    print("  weights (4 B) + gradients (4 B) + two optimiser values per weight (8 B) = 16 bytes per parameter, before activations")
    for b in (0.1, 1, 7):
        print(f"  {b:>5g}B parameters -> {b * 16:>6.1f} GB just for those three")


if __name__ == "__main__":
    main()
