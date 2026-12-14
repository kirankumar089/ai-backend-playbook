from typing import TypedDict
from langgraph.graph import StateGraph, END

class State(TypedDict):
    count: int
    answer: str

def start(state): return {"count": 0, "answer": ""}
def step(state): return {"count": state["count"] + 1}
def finish(state): return {"answer": "done after " + str(state["count"])}
def route(state): return "step" if state["count"] < 3 else "finish"
graph = StateGraph(State)
graph.add_node("start", start); graph.add_node("step", step); graph.add_node("finish", finish)
graph.set_entry_point("start"); graph.add_conditional_edges("start", route, {"step": "step", "finish": "finish"})
graph.add_conditional_edges("step", route, {"step": "step", "finish": "finish"})
graph.add_edge("finish", END)
print("LANGGRAPH", graph.compile().invoke({"count": 0, "answer": ""}))

def plain():
    state = {"count": 0, "answer": ""}
    while state["count"] < 3: state["count"] += 1
    state["answer"] = "done after " + str(state["count"])
    return state
print("PLAIN", plain())
print("Compare: graph declares nodes and routes; plain function has fewer moving parts.")
