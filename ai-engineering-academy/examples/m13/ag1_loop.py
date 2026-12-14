import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools


class Recorder:
    def __init__(self):
        self.model, self.inputs, self.histories = RuleAgentModel(), [], []

    def messages_create(self, **kwargs):
        reply = self.model.messages_create(**kwargs)
        self.inputs.append(reply["usage"]["input_tokens"])
        self.histories.append(list(kwargs["messages"]))
        return reply


def main():
    tools.reset()
    recorder = Recorder()
    normal = run_agent(recorder, "What is the status and refund policy for ticket T-00001?", max_steps=4)
    for n, history in enumerate(recorder.histories, 1):
        labels = ["user(goal)" if m["role"] == "user" and isinstance(m["content"], str) else "assistant(tool_request)" if m["role"] == "assistant" else "user(tool_result)" for m in history]
        print(f"before step {n}: [{', '.join(labels)}]")
    print("input usage per step:", recorder.inputs, "sum:", normal.usage["input_tokens"])
    print(f"normal exit: {normal.status}; steps={normal.steps}; tools={normal.tool_calls}")
    loop = run_agent(RuleAgentModel("loop"), "What is the refund policy?", max_steps=3)
    print("loop mode, max_steps=3:")
    print(format_trace(loop))
    print(f"limit exit: {loop.status}; steps={loop.steps}; tools={loop.tool_calls}")
    class BrokenModel:
        def messages_create(self, **kwargs):
            raise RuntimeError("stand-in call failed")
    try:
        run_agent(BrokenModel(), "test", max_steps=2)
    except RuntimeError as exc:
        print("error exit handled by caller:", str(exc))
    tools.reset()


if __name__ == "__main__":
    main()
