import json
from pathlib import Path
import tempfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from offline_agents import tools as T

class State(TypedDict):
    approved: bool | None
    result: str | None

def raw_resume():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        state = {"messages": ["refund request"], "step": 0, "tool_results": [], "pending": None, "approved": None, "result": None}
        checkpoints = []
        for n in range(1, 4):
            state["step"] = n
            if n == 2: state["pending"] = {"action": "issue_refund", "ticket_id": "T-00001", "amount": 25}
            file = path / ("step-" + str(n) + ".json")
            file.write_text(json.dumps(state, sort_keys=True), encoding="utf-8")
            checkpoints.append(file)
            if n == 2: print("CRASH after checkpoint", n); break
        restored = json.loads(checkpoints[-1].read_text(encoding="utf-8"))
        restored["approved"] = True; restored["result"] = "refunded"; restored["pending"] = None
        print("RAW RESUME", restored["result"], "step", restored["step"], "approved", restored["approved"])
raw_resume()

def gate(state):
    action = {"action": "issue_refund", "ticket_id": "T-00001", "amount": 25}
    ok = interrupt(action)
    if ok:
        result, _ = T.call_tool(action["action"], {"ticket_id": action["ticket_id"], "amount": action["amount"]})
        return {"approved": True, "result": result["refunded"] if isinstance(result, dict) else "refunded"}
    return {"approved": False, "result": "rejected"}

g = StateGraph(State); g.add_node("gate", gate); g.set_entry_point("gate"); g.add_edge("gate", END)
saver = InMemorySaver(); app = g.compile(checkpointer=saver); cfg = {"configurable": {"thread_id": "refund-demo"}}
T.reset()
paused = app.invoke({"approved": None, "result": None}, cfg)
print("PAUSED", paused["__interrupt__"][0].value, "next", app.get_state(cfg).next)
finished = app.invoke(Command(resume=True), cfg)
print("LANGGRAPH RESUME", finished["approved"], finished["result"], "refund ledger rows", len(T.LEDGER), "checkpoints", len(list(saver.list(cfg))))
