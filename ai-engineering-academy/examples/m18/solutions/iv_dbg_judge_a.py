"""Symptom: the judge always picks answer A, whatever the pair contains."""


def judge(pair):
    return "A"          # hand-written rule: never reads the second answer


pairs = [("A is better", "B is better")] * 2 + [("B is better", "A is better")] * 2
first = [judge(p) for p in pairs]
swapped = [judge(p[::-1]) for p in pairs]
flips = sum(a != b for a, b in zip(first, swapped))
print("picks on the original order:", " ".join(first))
print("picks after swapping each pair:", " ".join(swapped))
print(f"verdict changes on swap: {flips}/4 (a content-reading judge changes 2 of 4 here)")
print("symptom: identical verdicts under a swap -> the judge follows position, not content")
print("fix: run the swap probe before trusting any judge score; reject a 0-change judge")
print("This judge is a hand-written rule, not a language model.")
