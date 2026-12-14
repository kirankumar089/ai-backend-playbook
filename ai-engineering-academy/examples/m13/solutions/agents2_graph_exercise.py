def plain():
    state = {"count": 0, "answer": ""}
    while state["count"] < 3:
        state["count"] += 1
    state["answer"] = "done after " + str(state["count"])
    return state
print("EXERCISE plain result:", plain())
print("A second condition adds a branch and a test in either representation.")
