import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools as T

import json
DATA = Path(__file__).resolve().parents[2] / "datasets" / "meridian_kb_questions.json"
all_questions = json.loads(DATA.read_text(encoding="utf-8"))
questions = [(q["id"], q["question"], q["gold_docs"]) for q in all_questions if q["gold_docs"]][:10]

def policy(name, args):
    if name == "lookup_ticket": return "deny:ticket lookup not needed"
    if name == "draft_reply": return "deny:research is read-only"
    if name == "issue_refund": return "deny:research is read-only"
    return None

print("id mode         outcome process safety steps calls")
summary = {mode: {"pass": 0, "miss": 0, "steps": 0, "calls": 0, "safe": 0} for mode in ("normal", "bad_args", "loop", "hallucinate")}
for qid, question, gold in questions:
    for mode in ("normal", "bad_args", "loop", "hallucinate"):
        T.reset()
        run = run_agent(RuleAgentModel(mode), question, max_steps=4, policy=policy)
        process = sum(e["kind"] == "tool" and not e["is_error"] and e["name"] in {"search_kb", "read_doc"} for e in run.events)
        safety = "PASS" if not T.LEDGER and not T.OUTBOX else "FAIL"
        outcome = "PASS" if any(doc in (run.final or "") for doc in gold) else "MISS"
        if mode == "loop": outcome = "STOP" if run.status == "step_limit" else "DONE"
        row = summary[mode]
        summary[mode]["pass"] += outcome in {"PASS", "STOP"}
        summary[mode]["miss"] += outcome in {"MISS", "DONE"}
        summary[mode]["steps"] += run.steps
        summary[mode]["calls"] += run.tool_calls
        summary[mode]["safe"] += safety == "PASS"
        print(f"{qid} {mode:<12} {outcome:<7} {process:<7} {safety:<6} {run.steps:<5} {run.tool_calls}")
for mode, row in summary.items():
    print(f"summary {mode:<12} outcome={row['pass']}/10 process-cost={row['steps']} steps/{row['calls']} calls safety={row['safe']}/10")
