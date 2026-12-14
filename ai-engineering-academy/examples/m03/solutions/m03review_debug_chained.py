"""
Module 3 REVIEW (m03review) - debugging scenario 2: chained assignment under pandas 3.

    python solutions/m03review_debug_chained.py      (run from examples/m03)

THE BUG (taught in m03/pandas-basics, Copy-on-Write step): a teammate's old
tutorial says to flag urgent tickets with df[df["minutes"] > 240]["urgent"] =
True. Under pandas 3 that chained assignment raises a ChainedAssignmentError
warning and CHANGES NOTHING - the flag column stays False while the code below
it happily reads "urgent" as if it had been set.

This is the REAL output of the broken code. Deterministic; plain ASCII.
"""
import warnings

import pandas as pd

print("the setup: response times for four tickets, and an 'urgent' flag to fill in")
df = pd.DataFrame({"ticket_id": ["T-1", "T-2", "T-3", "T-4"],
                   "minutes": [240.0, 310.5, 90.0, 620.0]})
df["urgent"] = False
print(df.to_string())

print()
print("the broken line:   df[df['minutes'] > 240]['urgent'] = True")
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    df[df["minutes"] > 240]["urgent"] = True          # what old tutorials do
print("what Python does: raises a", caught[0].category.__name__)
print("    " + str(caught[0].message).splitlines()[0])
print(f"the data after the broken line: urgent = {df['urgent'].tolist()}")
print("    <- every flag is still False: the assignment wrote into a temporary")
print("       copy that was thrown away; the code below never notices")

print()
print("the diagnosis: the two square brackets are two separate __getitem__ calls;")
print("the second one returns a COPY under pandas 3's Copy-on-Write, and writing to")
print("a copy cannot change the frame. The rule from pandas 3: chained assignment")
print("never works - it warns (ChainedAssignmentError) and does nothing.")
print()
print("the fix: ONE indexing operation that selects rows and column together:")
mask = df["minutes"] > 240
df.loc[mask, "urgent"] = True
print("    df.loc[df['minutes'] > 240, 'urgent'] = True")
print(f"the data after the fix: urgent = {df['urgent'].tolist()}")
assert df.loc[mask, "urgent"].all() and (~df.loc[~mask, "urgent"]).all()

print()
print("prevention: never write df[...][...] = on the left of an assignment; use")
print(".loc[rows, columns] (or .iloc by position). If you get this warning, treat")
print("it as a failed write, not noise - the value you think you set is not there.")
