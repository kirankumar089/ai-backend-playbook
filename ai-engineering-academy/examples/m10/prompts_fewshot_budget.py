"""
Module 10 / Lesson "prompting": a few-shot prompt builder with a token budget.

Few-shot prompting = putting worked examples IN the prompt. Examples cost tokens like any other text, so a prompt
builder that adds examples has to count. This script:
  * measures the same text with the stand-in's crude counter (offline_llm.fakechat.count_tokens: words and
    punctuation marks) and with the REAL GPT-2 tokenizer (examples/m09/data/gpt2_tokenizer.json, loaded offline);
  * builds a system + examples + user prompt under a budget, showing how many examples fit;
  * prints GPT-2 token ids for one example so the lesson can show text really does split into sub-word pieces.

Token strings contain U+0120 (a GPT-2 notation for a leading space), which some consoles cannot print, so this
script renders it as '#'. The counts, not the glyphs, are the point.

Run from examples/m10:  python prompts_fewshot_budget.py     (offline; no key)
"""
import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                       # so `offline_llm` imports
from offline_llm.fakechat import count_tokens              # noqa: E402

GPT2 = Tokenizer.from_file(str(HERE.parent / "m09" / "data" / "gpt2_tokenizer.json"))


def gpt2_count(text):
    return len(GPT2.encode(text).ids)


def show_tokens(tokens):
    """ASCII-safe rendering. GPT-2's byte-level notation marks a leading space with U+0120 and a newline with
    U+010A; some consoles cannot print those, so this script shows them as '#' and '<nl>' instead."""
    out = []
    for t in tokens:
        s = t.replace("Ġ", "#").replace("Ċ", "<nl>")
        out.append("".join(ch if ord(ch) < 128 else "?" for ch in s))
    return out


SYSTEM = "You triage support tickets for a software company. Reply urgent or not-urgent only."

# Worked examples: each is one exchange, exactly the shape the model is asked to produce.
EXAMPLES = [
    ("the whole site is down, customers cannot pay", "urgent"),
    ("how do I reset my password", "not-urgent"),
    ("our checkout page is borked and sales are losing orders", "urgent"),
    ("question about the invoice format", "not-urgent"),
    ("the database is unreachable after the update", "urgent"),
    ("can I change the colour of my dashboard", "not-urgent"),
]
USER = "status page shows errors and nobody can log in"
BUDGET = 120

EXAMPLE_TEMPLATE = "Ticket: {ticket}\nTriage: {answer}\n\n"


def build(system, examples, user, budget, counter):
    """Pack worked examples into the prompt until the budget is reached. Returns (prompt, kept, used)."""
    head = system + "\n\n"
    kept, used = [], counter(head)
    for ticket, answer in examples:
        block = EXAMPLE_TEMPLATE.format(ticket=ticket, answer=answer)
        need = counter(block)
        if used + need + counter("Ticket: " + user) > budget:
            break
        kept.append(block)
        used += need
    return head + "".join(kept) + "Ticket: " + user, kept, used


def main():
    print("The same text, counted two ways (the stand-in's crude counter vs the real GPT-2 tokenizer):")
    print(f"{'text':<58}{'crude':>6}{'gpt2':>6}")
    rows = [("system prompt", SYSTEM)] + [(f"example {i + 1} block", EXAMPLE_TEMPLATE.format(ticket=t, answer=a))
                                          for i, (t, a) in enumerate(EXAMPLES[:4])] + [("user message", USER)]
    for label, text in rows:
        print(f"{label:<58}{count_tokens(text):>6}{gpt2_count(text):>6}")

    ex_text = EXAMPLE_TEMPLATE.format(ticket=EXAMPLES[0][0], answer=EXAMPLES[0][1])
    enc = GPT2.encode(ex_text)
    print("\nOne example block, as GPT-2 really splits it (U+0120, a leading space, printed as '#'):")
    print("  tokens:", show_tokens(enc.tokens)[:16])
    print(f"  ids:    {enc.ids[:16]}  ({len(enc.ids)} tokens for {len(ex_text)} characters)")

    for counter, name in [(count_tokens, "crude counter"), (gpt2_count, "GPT-2 tokenizer")]:
        prompt, kept, used = build(SYSTEM, EXAMPLES, USER, BUDGET, counter)
        print(f"\nBudget {BUDGET} tokens, counted with the {name}:")
        print(f"  examples that fit: {len(kept)} of {len(EXAMPLES)}   tokens used: {used}")
    prompt, kept, used = build(SYSTEM, EXAMPLES, USER, BUDGET, gpt2_count)
    print("\nThe assembled prompt (GPT-2 counting):")
    print(prompt)
    head_cost = gpt2_count(SYSTEM + "\n\n")
    kept_costs = [gpt2_count(b) for b in kept]
    final_cost = gpt2_count("Ticket: " + USER)
    print(f"\nPieces counted one by one (GPT-2): head {head_cost} + examples {' + '.join(str(c) for c in kept_costs)} = {sum(kept_costs)} + final line {final_cost} "
          f"= {head_cost + sum(kept_costs) + final_cost}")
    print(f"Whole string counted at once (GPT-2): {gpt2_count(prompt)}  -> counting pieces and counting the whole differ by "
          f"{gpt2_count(prompt) - (head_cost + sum(kept_costs) + final_cost)}")
    print(f"\nWhole prompt tokens, GPT-2: {gpt2_count(prompt)} (budget {BUDGET}); "
          f"crude counter says {count_tokens(prompt)} - the two counters disagree, and a provider bills by its own.")
    print("A real provider's count comes from ITS tokenizer and differs from both of these.")


if __name__ == "__main__":
    main()
