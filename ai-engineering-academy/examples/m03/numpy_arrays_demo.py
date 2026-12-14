"""NumPy array layout, dtype, shape, reductions, NaNs, and Meridian statistics."""
import csv
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def main():
    print("NumPy version:", np.__version__)
    values = [1, 2, 3, 4]
    a = np.array(values, dtype=np.int64)
    print("list values:", values)
    print("array:", a.tolist(), "dtype:", a.dtype, "itemsize:", a.itemsize, "nbytes:", a.nbytes)
    print("list getsizeof:", sys.getsizeof(values), "array getsizeof:", sys.getsizeof(a))
    print("array C-contiguous:", bool(a.flags.c_contiguous), "strides:", a.strides)
    print("shape:", a.shape, "ndim:", a.ndim, "size:", a.size)

    small = np.array([120, 120], dtype=np.int8)
    print("int8 addition:", (small + np.array([10, 10], dtype=np.int8)).tolist())
    precise = np.array([1.0, 1.0001], dtype=np.float32)
    half = precise.astype(np.float16)
    print("float32 values:", [float(x) for x in precise])
    print("converted float16:", [float(x) for x in half])
    print("float16 max:", float(np.finfo(np.float16).max), "epsilon:", float(np.finfo(np.float16).eps))
    print("float32 max:", float(np.finfo(np.float32).max), "epsilon:", float(np.finfo(np.float32).eps))
    print("bool dtype:", np.array([True, False]).dtype, "string dtype:", np.array(["low", "high"]).dtype)

    print("zeros:", np.zeros((2, 3), dtype=np.int64).tolist())
    print("ones:", np.ones(3, dtype=np.float32).tolist())
    print("arange:", np.arange(0, 6, 2).tolist())
    print("linspace:", np.linspace(0.0, 1.0, 5).tolist())
    print("seeded random:", np.random.default_rng(7).integers(0, 10, size=4).tolist())

    grid = np.arange(6).reshape(2, 3)
    flat = grid.ravel()
    print("reshaped:", grid.tolist(), "shape:", grid.shape, "strides:", grid.strides)
    print("ravel shares memory:", bool(np.shares_memory(grid, flat)), "base exists:", flat.base is not None)
    copied = np.arange(6).reshape(2, 3).T.ravel()
    transposed = np.arange(6).reshape(2, 3).T
    print("transposed ravel shares memory:", bool(np.shares_memory(transposed, copied)), "base exists:", copied.base is not None)

    matrix = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    print("sum all:", float(matrix.sum()), "mean:", float(matrix.mean()), "std:", float(matrix.std()))
    print("min:", float(matrix.min()), "argmax flat:", int(matrix.argmax()))
    print("sum axis 0:", matrix.sum(axis=0).tolist(), "sum axis 1:", matrix.sum(axis=1).tolist())
    scores = np.array([2.0, 5.0, 1.0, 5.0])
    mask = scores >= 3
    print("mask:", mask.tolist(), "selected:", scores[mask].tolist())
    print("where:", np.where(mask, "keep", "review").tolist())

    floats = np.array([0.1, 0.2, np.nan])
    print("0.1 + 0.2:", repr(float(0.1 + 0.2)), "isclose to 0.3:", bool(np.isclose(0.1 + 0.2, 0.3)))
    print("nan propagates through mean:", bool(np.isnan(floats.mean())))
    print("nan count:", int(np.isnan(floats).sum()), "nanmean:", float(np.nanmean(floats)))

    path = ROOT / "datasets" / "tickets_clean.csv"
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    response = np.array([
        float(row["first_response_min"]) if row["first_response_min"] else np.nan
        for row in rows
    ], dtype=np.float64)
    missing = np.isnan(response)
    print("Meridian clean-ticket rows:", len(rows))
    print("missing first-response values:", int(missing.sum()))
    print("ordinary mean is NaN:", bool(np.isnan(response.mean())))
    print("available-response mean minutes:", round(float(np.nanmean(response)), 3))
    print("available-response std minutes:", round(float(np.nanstd(response)), 3))
    print("available-response minimum minutes:", round(float(np.nanmin(response)), 3))
    print("available-response maximum minutes:", round(float(np.nanmax(response)), 3))
    print("response values at least 60 minutes:", int((response[~missing] >= 60).sum()))


if __name__ == "__main__":
    main()
