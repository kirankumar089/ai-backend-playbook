from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

def approve(state):
    accepted = interrupt({"action": "draft_reply", "ticket_id": "T-00001", "text": "Please review."})
    return {"accepted": bool(accepted)}
graph = StateGraph(dict); graph.add_node("approval", approve); graph.set_entry_point("approval"); graph.add_edge("approval", END)
app = graph.compile(checkpointer=InMemorySaver()); cfg = {"configurable": {"thread_id": "exercise"}}
app.invoke({"accepted": None}, cfg)
print("reject:", app.invoke(Command(resume=False), cfg)["accepted"])
