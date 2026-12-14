"""Reference solution for the limitations exercise; run from examples/m01."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rule_vs_learned import learned_predict, load, split, train  # noqa: E402

train_rows, test_rows = split(load())
model = train(train_rows)
urgent_test = sum(label for _, label in test_rows)
true_positives = sum(label == 1 and learned_predict(text, model) for text, label in test_rows)
recall = true_positives / urgent_test
print(f"Measured recall on the synthetic held-back tickets: {recall:.1%}")

for false_alarm_rate in (0.02, 0.005):
    print(f"\nScenario only: assume false alarms on {false_alarm_rate:.1%} of ordinary tickets.")
    for prevalence in (0.28, 0.05, 0.01):
        urgent = 100 * prevalence
        ordinary = 100 - urgent
        true_alerts = recall * urgent
        false_alerts = false_alarm_rate * ordinary
        precision = true_alerts / (true_alerts + false_alerts)
        print(f"  urgent share {prevalence:.0%}: {true_alerts:.2f} true alerts + {false_alerts:.2f} false alerts per 100; {precision:.1%} of alerts truly urgent")
print("Every scenario rate other than recall is assumed; results are arithmetic, not production measurements.")
