import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import ScriptedModel, RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools


def reflect_and_retry():
    first, failed = tools.call_tool("calculator", {"expression": "8/0"})
    reflection = f"The attempt failed: {first}. Check the denominator before retrying."
    second, failed_again = tools.call_tool("calculator", {"expression": "8/2"})
    return failed, reflection, second, failed_again


def main():
    planner = ScriptedModel([json.dumps(["look up ticket T-00001", "search refund policy"])])
    reply = planner.messages_create(messages=[{"role": "user", "content": "status and refund policy"}])
    plan = json.loads(reply["content"][0]["text"])
    print("inspectable plan:", " -> ".join(plan))
    allowed = ("look up ticket", "search")
    valid = all(any(task.startswith(prefix) for prefix in allowed) for task in plan)
    print("plan allow-list check:", valid)
    assert valid
    invalid_plan = ["run arbitrary shell"]
    print("invalid plan rejected:", not all(any(task.startswith(prefix) for prefix in allowed) for task in invalid_plan))
    for task in plan:
        tools.reset()
        run = run_agent(RuleAgentModel(), task, max_steps=4)
        print(f"execute {task!r}: {run.status}, model steps={run.steps}, tool calls={run.tool_calls}")
    failed, reflection, answer, failed_again = reflect_and_retry()
    print("first attempt failed:", failed)
    print("reflection:", reflection)
    print("retry result:", answer, "failed=", failed_again)


if __name__ == "__main__":
    main()
