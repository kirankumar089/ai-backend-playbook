"""Exercise solution: summarize ticket minutes by team with plain Python."""
from collections import defaultdict


tickets = [
    {"team": "search", "minutes": 18},
    {"team": "billing", "minutes": 12},
    {"team": "search", "minutes": 22},
    {"team": "billing", "minutes": 8},
]
minutes_by_team = defaultdict(list)
for ticket in tickets:
    minutes_by_team[ticket["team"]].append(ticket["minutes"])
for team, minutes in sorted(minutes_by_team.items()):
    average = sum(minutes) / len(minutes)
    print(f"{team}: {average:.1f} minutes across {len(minutes)} tickets")
