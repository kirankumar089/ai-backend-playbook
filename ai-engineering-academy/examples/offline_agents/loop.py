"""
loop: the smallest honest agent loop, in about 60 lines, so lessons can show every part of it and then add one safeguard at a time. (Coordinator-owned.)

    run_agent(model, goal, tools=..., max_steps=8, approve=None, policy=None, on_event=None) -> Run

THE LOOP (this is the whole idea of an agent):
    messages = [user goal]
    repeat up to max_steps times:
        reply = model(messages)                       # the model decides: answer, or ask for a tool
        if reply asks for tools: run each one, append the results as observations, go round again
        else: the text is the final answer, stop
    if the limit is reached first, stop with status "step_limit" (the safeguard against a runaway loop)

Safeguards you can switch on, each one a few lines:
    max_steps    hard stop on the number of model calls
    policy       a function (name, args) -> None | "deny:<reason>": checked BEFORE a tool runs; a denied call becomes an error observation, the tool never runs
    approve      a function (name, args) -> bool: called for every tool whose SIDE_EFFECTS is "dangerous"; False means the call is refused (human-in-the-loop)
    on_event     called with every event dict, so a lesson can print a TRACE

A Run holds: status ("done" | "step_limit"), final (the answer text or None), steps (model calls made), events (the trace), messages, tool_calls (count), usage (summed token counts).
The model is anything with messages_create(messages=, system=, tools=, max_tokens=) returning an Anthropic-Messages-shaped dict: the scripted stand-ins in agent_model.py,
or a REAL client wrapped the same way (Not run here: the real call is the same loop with `client.messages.create(...)` in place of `model.messages_create(...)`).
"""
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from offline_agents import tools as T  # noqa: E402


@dataclass
class Run:
    status: str = "running"
    final: str = None
    steps: int = 0
    tool_calls: int = 0
    events: list = field(default_factory=list)
    messages: list = field(default_factory=list)
    usage: dict = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0})


SYSTEM = "You are a support agent for Meridian Support Cloud. Use the tools; answer only from what they return; cite document ids."


def run_agent(model, goal, tools=None, max_steps=8, approve=None, policy=None, on_event=None, system=SYSTEM, messages=None):
    tools = tools or T.SCHEMAS
    run = Run(messages=list(messages) if messages else [{"role": "user", "content": goal}])

    def emit(kind, **kw):
        ev = {"n": len(run.events) + 1, "kind": kind, **kw}
        run.events.append(ev)
        if on_event:
            on_event(ev)

    for step in range(1, max_steps + 1):
        reply = model.messages_create(messages=run.messages, system=system, tools=tools, max_tokens=1024)
        run.steps = step
        for k in run.usage:
            run.usage[k] += reply["usage"][k]
        run.messages.append({"role": "assistant", "content": reply["content"]})
        text = " ".join(b["text"] for b in reply["content"] if b["type"] == "text").strip()
        calls = [b for b in reply["content"] if b["type"] == "tool_use"]
        emit("model", step=step, text=text, tool_calls=[(c["name"], c["input"]) for c in calls], stop_reason=reply["stop_reason"])
        if not calls:
            run.status, run.final = "done", text
            emit("final", text=text)
            return run
        results = []
        for c in calls:
            name, args = c["name"], c["input"]
            run.tool_calls += 1
            verdict = policy(name, args) if policy else None
            if verdict:
                out, err = verdict.replace("deny:", "denied by policy: ").strip(), True
            elif approve and T.SIDE_EFFECTS.get(name) == "dangerous" and not approve(name, args):
                out, err = "a person declined this action", True
            else:
                out, err = T.call_tool(name, args)
            emit("tool", step=step, name=name, args=args, result=out[:300], is_error=err)
            results.append({"type": "tool_result", "tool_use_id": c["id"], "content": out, **({"is_error": True} if err else {})})
        run.messages.append({"role": "user", "content": results})
    run.status = "step_limit"
    emit("stop", reason=f"reached max_steps={max_steps}")
    return run


def format_trace(run):
    """One line per event, plain ASCII: what a person reads to debug a run."""
    out = []
    for e in run.events:
        if e["kind"] == "model":
            calls = ", ".join(f"{n}({json.dumps(a, sort_keys=True)})" for n, a in e["tool_calls"]) or "no tool call"
            out.append(f"{e['n']:>2} model  step {e['step']}: {calls}" + (f"  | says: {e['text'][:60]}" if e["text"] else ""))
        elif e["kind"] == "tool":
            out.append(f"{e['n']:>2} tool   {e['name']} -> {'ERROR ' if e['is_error'] else ''}{e['result'][:70]!r}")
        elif e["kind"] == "final":
            out.append(f"{e['n']:>2} final  {e['text'][:90]!r}")
        else:
            out.append(f"{e['n']:>2} stop   {e['reason']}")
    return "\n".join(out)
