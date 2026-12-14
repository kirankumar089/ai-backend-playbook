"""
selftest: checks that the stand-ins in this package behave as their docstrings claim. Run:  python selftest.py   (from examples/offline_llm/)

Prints one PASS line per check and exits non-zero on the first failure, so a change to a stand-in that breaks a lesson is caught here.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from offline_llm import tokenizer_bpe as bpe                       # noqa: E402
from offline_llm.fakechat import to_ollama_style, to_openai_style  # noqa: E402
from offline_llm.scenarios import LOOKUP_TICKET_TOOL, lookup_ticket, ticket_assistant  # noqa: E402
from offline_llm.toylm import make_model                           # noqa: E402


def check(name, ok):
    print(("PASS  " if ok else "FAIL  ") + name)
    if not ok:
        sys.exit(1)


def main():
    m = make_model()
    p = m.next_probs("the")
    check("next-token probabilities sum to 1", abs(sum(p.values()) - 1) < 1e-9)
    check("temperature 0 always picks the likeliest token", len({m.generate(random.Random(s), temperature=0, max_tokens=3) for s in range(5)}) == 1)
    flat = m.apply_temperature(p, 5.0)
    sharp = m.apply_temperature(p, 0.2)
    top = max(p, key=p.get)
    check("high temperature flattens, low temperature sharpens", flat[top] < p[top] < sharp[top])
    check("top-k keeps exactly k tokens and renormalises", len(m.top_k(p, 3)) == 3 and abs(sum(m.top_k(p, 3).values()) - 1) < 1e-9)
    check("top-p keeps the smallest set reaching p", sum(p[w] for w in m.top_p(p, 0.3)) >= 0.3)
    check("same seed, same text", m.generate(random.Random(7)) == m.generate(random.Random(7)))

    merges, _ = bpe.learn_bpe({"low": 5, "lower": 2, "newest": 6, "widest": 3}, 5)
    check("BPE learns the paper's first merge on the paper's dictionary", merges[0] == ("e", "s"))
    check("BPE encodes an unseen word as known pieces", "".join(bpe.encode_word("lowest", merges)).replace("</w>", "") == "lowest")

    chat = ticket_assistant()
    r = chat.messages_create(messages=[{"role": "user", "content": "status of T-00003?"}], tools=[LOOKUP_TICKET_TOOL])
    check("a ticket id triggers a tool_use block", r["stop_reason"] == "tool_use" and r["content"][-1]["type"] == "tool_use")
    tu = r["content"][-1]
    result = [{"type": "tool_result", "tool_use_id": tu["id"], "content": json.dumps(lookup_ticket(**tu["input"]))}]
    r2 = chat.messages_create(messages=[{"role": "user", "content": "status of T-00003?"}, {"role": "assistant", "content": r["content"]}, {"role": "user", "content": result}])
    check("a tool_result is answered with end_turn", r2["stop_reason"] == "end_turn")
    check("the OpenAI-style reshaping has the documented field names", set(to_openai_style(r2)["usage"]) == {"prompt_tokens", "completion_tokens", "total_tokens"})
    check("the Ollama-style reshaping has message and done", set(to_ollama_style(r2)) == {"message", "done"})
    over = chat.messages_create(messages=[{"role": "user", "content": "help " * 3000}])
    check("an over-long prompt is refused with an error object", over["type"] == "error")
    print("all checks passed")


if __name__ == "__main__":
    main()
