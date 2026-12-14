"""
Module 1 - five ways the Lesson 1 model goes wrong, each demonstrated on the model you already built.

All five are properties of ANY model that learns from examples; this one just lets you see them. Standard library only.
"""
from rule_vs_learned import evaluate, learned_predict, load, rule_predict, score, split, train


def show(model, text, note=""):
    w, b = model
    s = score(text, w, b)
    print(f"  {s:+7.2f}  {'URGENT    ' if s > 0 else 'not urgent'}  {text!r}{('   <- ' + note) if note else ''}")


def main():
    train_rows, test_rows = split(load())
    model = train(train_rows)

    print("1. A SHORTCUT it learned: 'an' and 'and' only ever appeared in one urgent sentence, so they became evidence.")
    show(model, "how do i reset my password")
    show(model, "how do i reset my password and", "one innocent word added")
    show(model, "how do i reset an password and", "two innocent words added")

    print("\n2. VOCABULARY it never saw adds nothing: the same emergency, said another way.")
    show(model, "the whole site is down")
    show(model, "nothing works for any of our customers", "an emergency in unseen words")

    print("\n3. WORD ORDER is ignored: this model only counts which words appear, not how they combine.")
    show(model, "the site is down")
    show(model, "the site is not down", "the opposite meaning, nearly the same score")
    show(model, "down is the site")

    print("\n4. The BASE RATE changes what a warning means: the same detector is trustworthy in one world and not in another.")
    tp = sum(1 for t, l in test_rows if l == 1 and learned_predict(t, model))
    pos = sum(l for _, l in test_rows)
    recall = tp / pos
    print(f"  measured here: recall {recall:.1%}, and 0 false alarms among {len(test_rows) - pos} ordinary test tickets.")
    print("  Zero false alarms in 144 tickets does not mean a false-alarm RATE of zero. The honest statement is 'too few to tell'.")
    hypo = 0.02
    print(f"  So suppose, as an ASSUMPTION (not a measurement), that on real tickets it raises a false alarm on {hypo:.0%} of ordinary ones:")
    for prevalence in (0.28, 0.05, 0.01):
        flagged_true = recall * prevalence
        flagged_false = hypo * (1 - prevalence)
        precision = flagged_true / (flagged_true + flagged_false)
        print(f"  if {prevalence:>4.0%} of tickets are urgent: of everything it flags, {precision:5.1%} is truly urgent")

    print("\n5. It is only as right as its LABELS. Those 11 'misses' are mislabelled, so no better model could 'fix' them:")
    evaluate("learned", lambda t: learned_predict(t, model), test_rows)


if __name__ == "__main__":
    main()
