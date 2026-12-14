"""Small runnable tour of Python's everyday data and function patterns."""
from operator import itemgetter


def summarize(records, *, threshold=2):
    """Group record names by category; threshold is keyword-only."""
    grouped = {}
    for record in records:
        grouped.setdefault(record["category"], []).append(record["name"])
    selected = {key: names for key, names in grouped.items() if len(names) >= threshold}
    return sorted(selected.items(), key=itemgetter(0))


def make_prefixer(prefix):
    """Return a closure that remembers this call's prefix."""
    def add_prefix(text):
        return f"{prefix}: {text}"
    return add_prefix


rows = [
    {"name": "red", "category": "urgent"},
    {"name": "blue", "category": "routine"},
    {"name": "amber", "category": "urgent"},
]
print("groups:", summarize(rows))
print("default threshold:", summarize(rows, threshold=1))
print("closure:", make_prefixer("ticket")("T-7"))
print("unpack:", [(label, count) for label, count in [("urgent", 2), ("routine", 1)]])
print("true division:", 7 / 2, "floor division:", 7 // 2)
print("f-string:", f"{len(rows)} records; urgent={len(summarize(rows))}")
