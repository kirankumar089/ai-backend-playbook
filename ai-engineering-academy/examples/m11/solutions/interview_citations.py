"""Review exercise 5: parse [doc#chunk] citations and flag any that were never retrieved."""
import re

def citations(answer):
    return re.findall(r"\[([^\]#]+)#([^\]]+)\]", answer)

def validate(answer, retrieved):
    allowed = {(d, c) for d, c, _ in retrieved}
    return [pair for pair in citations(answer) if pair not in allowed]

# Retrieved context is a list of (doc_id, chunk_id, text) triples the pipeline actually fetched.
retrieved = [("MKB-001", "c1", "Refund requests must be opened within 30 calendar days of the original charge."),
             ("MKB-002", "c2", "Each invoice shows the workspace name, invoice ID, and payment status.")]

# 1. A grounded answer cites only retrieved pairs: nothing is flagged.
good = "Refund requests must be opened within 30 calendar days of the original charge. [MKB-001#c1]"
assert validate(good, retrieved) == []
print("grounded answer: citations", citations(good), "-> ungrounded: []")

# 2. An invented chunk id exists nowhere in the context: it must be flagged.
invented = "Refund requests must be opened within 30 calendar days. [MKB-001#c9]"
assert validate(invented, retrieved) == [("MKB-001", "c9")]
print(f"invented citation {citations(invented)} -> ungrounded {validate(invented, retrieved)}")

# 3. A valid pointer does not prove the claim: MKB-001#c1 exists but does not say 90 days.
wrong = "Refund requests must be opened within 90 days. [MKB-001#c1]"
assert validate(wrong, retrieved) == []
print("wrong-claim answer passes the pointer check: a citation is a pointer, not proof of the sentence")
