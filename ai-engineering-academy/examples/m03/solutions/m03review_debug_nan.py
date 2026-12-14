"""
Module 3 REVIEW (m03review) - debugging scenario 7: a NaN that quietly poisons a mean.

    python solutions/m03review_debug_nan.py      (run from examples/m03)

THE BUG (taught in m03/numpy-arrays and m03/pandas-basics): blanks in the
response-time column were filled with np.nan (the honest missing marker), but
the dashboard's average is computed with NumPy's ordinary np.mean - and NaN
propagates, so the whole average is NaN. The trap has two halves: np.mean on
NaN gives NaN (no error), while pandas' .mean() SILENTLY SKIPS NaN - the two
tools answer the same question differently, and either behaviour can be the
bug depending on which one the code promised.

This is the REAL output of the broken code. Deterministic; plain ASCII.
"""
import numpy as np
import pandas as pd

responses = np.array([240.0, 180.0, np.nan, 90.0, 620.0])   # one blank, filled with NaN
print("the data: first-response minutes, one blank filled with np.nan")
print("   ", responses.tolist())

print()
print("the symptom: the dashboard prints")
avg_broken = np.mean(responses)
print(f"    np.mean(responses)      -> {avg_broken}")
print("    <- not an error, not a warning: the whole average is NaN because ordinary")
print("       floating-point operations PROPAGATE NaN - a single blank poisoned the")
print("       summary for 4 real measurements (see m03/numpy-arrays: 'nan propagates")
print("       through mean').")

print()
print("the diagnosis: ask two questions. First, WHERE did the NaN come from - is it a")
print("real blank (keep it NaN) or a sentinel that leaked in (like the satisfaction 9)?")
print("Second, WHICH mean did the code promise: NumPy's ordinary mean (propagates NaN)")
print("or pandas' skip-NaN mean? Same word, two contracts:")
df = pd.DataFrame({"first_response_min": responses})
pandas_mean = df["first_response_min"].mean()
print(f"    df['col'].mean() (pandas) -> {pandas_mean}   <- skips NaN: the mean of 4 values")
print("       (pandas .sum() and .mean() skip NaN; == never matches NaN; isna() is the")
print("        only honest test for missing - all taught in m03/pandas-basics)")

print()
print("the fixes, and what each one COSTS:")
nanmean = np.nanmean(responses)
print(f"    np.nanmean(responses)    -> {nanmean}   <- excludes NaN deliberately")
print("       the cost: the summary now hides how much was missing. Report it next to the")
print(f"       number: {int(np.isnan(responses).sum())} of {len(responses)} values were missing.")
print("       (If the blank is 'not yet' - an open ticket - a plain average of what exists")
print("        answers a different question than the one asked; say so.)")

print()
print("prevention: after any fillna or NaN-fill step, print isnan(arr).sum() and put the")
print("missing-count on the dashboard next to the average. A mean that quietly changed")
print("denominator is the pandas trap from m03/pandas-basics: df['body_mass_g'].mean()")
print("averages 342 of 344 values - a defensible number only while it is stated.")
