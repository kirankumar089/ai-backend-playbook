from sklearn.metrics import precision_score, recall_score

# Invented triage cases; the positive class means genuinely urgent.
y_true = [1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0]
y_pred = [1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]
groups = ["A"] * 6 + ["B"] * 6
adjusted = y_pred[:6] + [1, 1, 0, 0, 0, 0]
def score(truth, pred):
    return (precision_score(truth, pred, zero_division=0), recall_score(truth, pred, zero_division=0))
def report(pred):
    out = {}
    for group in ("A", "B"):
        pairs = [(y, p) for y, p, g in zip(y_true, pred, groups) if g == group]
        truth, guesses = [x for x, _ in pairs], [x for _, x in pairs]
        p, r = score(truth, guesses)
        out[group] = {"selected": sum(guesses), "n": len(guesses), "precision": p, "recall": r}
    out["ratio"] = (out["B"]["selected"] / out["B"]["n"]) / (out["A"]["selected"] / out["A"]["n"])
    return out
base, equalized = report(y_pred), report(adjusted)
print("invented cases:", len(y_true))
for label, result in (("base", base), ("equalized selection", equalized)):
    print(label)
    for group in ("A", "B"):
        x = result[group]
        print(group, "selection", f"{x['selected']}/{x['n']}", "precision", f"{x['precision']:.2f}", "recall", f"{x['recall']:.2f}")
    print("B/A selection-rate ratio:", f"{result['ratio']:.2f}")
