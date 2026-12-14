import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.agent_model import ScriptedModel, RuleAgentModel
from offline_agents.loop import run_agent, format_trace
from offline_agents import tools


def main():
    tools.reset()
    script = ScriptedModel([
        {"text": "Thought: I need the record, not a guess.", "tool": ("lookup_ticket", {"ticket_id": "T-00001"})},
        "Ticket status: open.",
    ])
    run = run_agent(script, "What is the status of T-00001?", max_steps=3)
    print("ReAct-style trace (scripted stand-in):")
    print("Thought / Action / Observation / repeat")
    print(format_trace(run))
    tools.reset()
    bad = run_agent(RuleAgentModel("hallucinate"), "What is the status of T-00001?", max_steps=3)
    checked = any("resolved and closed" in bad.final and '"status": "resolved and closed"' in m.get("content", "") for m in bad.messages if isinstance(m.get("content"), str))
    # Deterministic guard: the stated status must occur in an actual lookup result.
    result_texts = [b.get("content", "") for m in bad.messages if isinstance(m.get("content"), list) for b in m["content"] if b.get("type") == "tool_result"]
    supported = any("resolved and closed" in text for text in result_texts)
    print("hallucinate-mode answer:", bad.final)
    print("status supported by lookup tool result:", supported)
    print("deterministic check:", "PASS" if not supported else "FAIL")


if __name__ == "__main__":
    main()
