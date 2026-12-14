import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel, ScriptedModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools


def main():
    goal = "What is the status and refund policy for ticket T-00001?"
    workflow_model = ScriptedModel(["I will use the fixed lookup-then-search workflow.", "The fixed workflow has both results."])
    history = [{"role": "user", "content": goal}]
    first = workflow_model.messages_create(messages=history)
    history.append({"role": "assistant", "content": first["content"]})
    fixed = tools.lookup_ticket("T-00001")
    policy = tools.search_kb("refund policy")
    history.append({"role": "user", "content": f"ticket={fixed}; policy={policy}"})
    second = workflow_model.messages_create(messages=history)
    print(f"workflow: fixed lookup then search; model calls={workflow_model.calls}; tool calls=2")
    print("workflow results:", fixed["status"], "and policy hit:", policy.split(" | ")[0])
    print("workflow final:", second["content"][0]["text"])
    tools.reset()
    run = run_agent(RuleAgentModel(), goal, max_steps=5)
    print(f"agent: status={run.status}; model calls={run.steps}; tool calls={run.tool_calls}")
    print("agent trace:")
    for line in format_trace(run).splitlines():
        print(line)
    abandoned = run_agent(RuleAgentModel("give_up"), "What is the status of T-00001?", max_steps=4)
    print(f"failure mode=give_up; status={abandoned.status}; tool calls={abandoned.tool_calls}; final={abandoned.final}")
    tools.reset()


if __name__ == "__main__":
    main()
