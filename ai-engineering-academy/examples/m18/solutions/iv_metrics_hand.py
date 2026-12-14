"""Hand-worked metric arithmetic from the model-evaluation lesson, confirmed by sklearn."""
from sklearn.metrics import cohen_kappa_score

ref, pred = "refund arrives in five days", "refund arrives after five days"
a, b = set(ref.split()), set(pred.split())
overlap = len(a & b)
f1 = 2 * overlap / (len(a) + len(b))
print(f"overlap={overlap} f1=2*{overlap}/({len(a)}+{len(b)})={f1:.3f}")
r1 = [1] * 15 + [0] * 5
r2 = [1] * 13 + [0] * 7
agree = sum(x == y for x, y in zip(r1, r2))
po = agree / 20
pe = (15 * 13 + 5 * 7) / 400
kappa = (po - pe) / (1 - pe)
print(f"agreement={agree}/20 po={po:.3f} pe={pe:.3f} kappa=({po:.3f}-{pe:.3f})/(1-{pe:.3f})={kappa:.3f}")
assert abs(f1 - 0.800) < 1e-9
assert abs(kappa - cohen_kappa_score(r1, r2)) < 1e-9
print("hand arithmetic confirmed: f1 0.800, kappa 0.765 (matches ev_model_metrics)")
