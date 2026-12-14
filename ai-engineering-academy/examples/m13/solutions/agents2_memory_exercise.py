facts = {"refund_window": "30 days", "support_hours": "weekday hours"}
def retrieve(query):
    q = set(query.lower().split())
    ranked = sorted(((len(q & set(k.replace("_", " ").split())), k, v) for k, v in facts.items()), reverse=True)
    return (ranked[0][1], ranked[0][2]) if ranked and ranked[0][0] else None
facts["refund_window"] = "14 days"
print("retrieved:", retrieve("refund window"))
print("eviction: keep current question; move prior decision to slow store")
