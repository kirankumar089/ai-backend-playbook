"""Six pieces of an evaluation tool in a tiny runnable offline harness."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent

def run(cases, mode):
    rows=[]
    for case in cases:
        # runner; assertion: expected substring in the stand-in reply
        result=run_agent(RuleAgentModel(mode=mode), case["goal"], max_steps=4)
        passed=case["expect"] in (result.final or "").casefold()
        rows.append({"id":case["id"],"pass":passed,"steps":result.steps,"status":result.status})
    return rows

def main():
    dataset=json.loads((Path(__file__).resolve().parent/"data"/"ev_tool_cases.json").read_text())
    for case in dataset: case["expect"]=case["expect"].casefold()
    before=run(dataset,"normal"); after=run(dataset,"hallucinate")
    print("dataset=2 cases; runner=RuleAgentModel; assertion=expected substring; candidate=hallucinate")
    for r in before: print("before "+json.dumps(r,sort_keys=True))
    for old,new in zip(before,after):
        if old["pass"]!=new["pass"]: print(f"comparison {old['id']}: {int(old['pass'])}->{int(new['pass'])}")
    passed=all(r["pass"] for r in after)
    print("CI gate: "+("PASS (exit 0)" if passed else "FAIL (exit 1)"))
    print("Six parts: dataset, runner, assertions, per-case JSON, comparison report, CI exit status.")
    if not passed: raise SystemExit(1)
if __name__=="__main__": main()
