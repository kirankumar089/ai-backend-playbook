import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents import tools

text, is_error = tools.call_tool("lookup_ticket", {"id": "T-00001"})
print("invalid arguments become an observation:", text)
assert is_error
for _ in range(2):
    tools.call_tool("issue_refund", {"ticket_id": "T-00001", "amount": 10})
print("attempts:", len(tools.LEDGER))
assert len(tools.LEDGER) == 2
tools.reset()
