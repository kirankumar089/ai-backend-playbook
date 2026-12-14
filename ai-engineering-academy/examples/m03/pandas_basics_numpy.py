"""
Module 3, lesson pandas-basics - a DataFrame is NumPy arrays plus labels.

    python pandas_basics_numpy.py       (run from examples/m03)

The previous lessons (m03/numpy-arrays, m03/numpy-broadcasting) built arrays; a DataFrame is what
you get when you give those arrays row labels and column names. Two-way street:
  pd.DataFrame({...})      columns from arrays (all the same length)
  df.to_numpy()            one big array (mixed dtypes become object in older pandas; see what 3 does)
  df['col'].to_numpy()     the raw array behind one column
"""
import numpy as np
import pandas as pd


def main():
    print("== build a frame from NumPy arrays ==")
    rng = np.random.default_rng(0)
    response = np.round(rng.uniform(10, 300, size=4), 1)
    df = pd.DataFrame(
        {
            "ticket": np.array(["T-1", "T-2", "T-3", "T-4"]),
            "minutes": response,                                   # a NumPy array becomes a column
            "over_hour": response > 60.0,                          # a NumPy boolean array
        },
        index=["r1", "r2", "r3", "r4"],                            # row labels: the index
    )
    print(df.to_string())
    print(df.dtypes.to_string())

    print("\n== vectorised NumPy works on the columns, because they ARE arrays ==")
    print("df['minutes'].to_numpy() * 60 ->", (df["minutes"].to_numpy() * 60).tolist())
    print("np.round(df['minutes'].to_numpy(), 0) ->", np.round(df["minutes"].to_numpy(), 0).tolist())

    print("\n== back the other way: df.to_numpy() ==")
    arr = df[["minutes", "over_hour"]].to_numpy()
    print("float + bool columns ->", arr.dtype, "(a NumPy array has ONE dtype, so mixed columns widen to object)")
    arr2 = df[["minutes"]].to_numpy()
    print("one float column ->", arr2.dtype, "and shape", arr2.shape)

    print("\n== a column shares the index; a Series can be built from an array + labels ==")
    s = pd.Series(response, index=df.index, name="minutes")
    print("same data as the column, and df['minutes'].to_numpy() is", "identical" if (s.to_numpy() == df["minutes"].to_numpy()).all() else "different")
    df["hours"] = df["minutes"] / 60
    print(df.to_string())


if __name__ == "__main__":
    main()
