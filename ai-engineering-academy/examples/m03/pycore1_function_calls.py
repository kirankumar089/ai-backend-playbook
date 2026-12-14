def build_request(ticket_id, *labels, priority="normal", **options):
    return ticket_id, labels, priority, options

request = build_request("T-7", "outage", "vip", priority="high", retry=True)
print("positional, varargs, keyword-only, kwargs:", request)
