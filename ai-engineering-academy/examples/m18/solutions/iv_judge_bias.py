"""Position-bias probe: a judge rule that always prefers the first answer."""
from sklearn.metrics import cohen_kappa_score

human = [1] * 10 + [0] * 10          # which answer the human preferred
judge = [1] * 20                     # hand-written rule: always pick the first answer
agree = sum(x == y for x, y in zip(human, judge))
po = agree / 20
pe = (sum(judge) / 20) * (sum(human) / 20) + (1 - sum(judge) / 20) * (1 - sum(human) / 20)
kappa = (po - pe) / (1 - pe)
print(f"agreement={agree}/20={po:.2f} kappa_hand={kappa:.2f} sklearn={cohen_kappa_score(human, judge):.2f}")
ordered = [1, 1, 1, 0]               # verdicts when the human's answer is presented first
swapped = [0, 1, 0, 0]              # verdicts after the same pairs are swapped
flips = sum(x != y for x, y in zip(ordered, swapped))
print(f"order swap flips={flips}/4={flips/4:.2f}")
assert kappa == 0.0 and flips == 2
print("probe verdict: agreement 0.50 with kappa 0.00 and 2/4 order flips -> position bias, not judgment")
print("All numbers come from a hand-written rule, not a language model.")
