from pathlib import Path
import re

EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE = re.compile(r"\b(?:\+?1[- .]?)?\(?\d{3}\)?[- .]?\d{3}[- .]?\d{4}\b")
TICKET = re.compile(r"\bT-\d{5}\b")
LINES = [
    ("Email alex@example.com", True), ("Call 415-555-0101", True),
    ("Ticket T-00001 needs review", True), ("Email sam@sample.org", True),
    ("Call (212) 555-0199", True), ("Ticket T-00002 closed", True),
    ("Email dev+qa@demo.net", True), ("Call +1 312 555 0144", True),
    ("Ticket T-00003 open", True), ("Email r@example.io", True),
    ("Call 617.555.0110", True), ("Ticket T-12345", True),
    ("Customer Alice called", True), ("Customer Bob wrote", True),
    ("Priya asked for help", True), ("Jordan needs a reply", True),
    ("The ticket is delayed", False), ("Plan is standard", False),
    ("No contact details here", False), ("Customer Casey replied", False),
]
def redact(text):
    return TICKET.sub("[ID]", PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", text)))
def detected(text):
    return bool(EMAIL.search(text) or PHONE.search(text) or TICKET.search(text))
TP = sum(label and detected(text) for text, label in LINES)
FP = sum(not label and detected(text) for text, label in LINES)
FN = sum(label and not detected(text) for text, label in LINES)
precision = TP / (TP + FP) if TP + FP else 0
recall = TP / (TP + FN) if TP + FN else 0
print("labelled lines:", len(LINES))
print("TP FP FN:", TP, FP, FN)
print("precision recall:", f"{precision:.2f}", f"{recall:.2f}")
print("name missed:", not detected("Customer Alice called"))

