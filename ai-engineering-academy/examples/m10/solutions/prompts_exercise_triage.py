"""
Reference solution for the "structured-outputs" exercise (Module 10).

The routing team wants a `team` field ("billing", "technical" or "account") in every triage reply. Extend the
contract, feed the errors back, and watch what happens against the stand-in:
  Part 1  the stand-in keeps answering with the OLD three-field JSON; the loop cannot fix what the script
          cannot produce, and ends with the attempt budget exhausted - the honest result;
  Part 2  a second puppet CAN add the field once the error names it; the same loop then recovers on attempt 2;
  Part 3  the new schema as JSON Schema (the Literal becomes an enum), and the confidence field as the
          unverifiable one: 0.9 for every ticket, whatever the question.

Run from examples/m10:  python solutions/prompts_exercise_triage.py     (offline; no key)
"""
import json
import re
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))            # examples/, so `offline_llm` imports
import anthropic                                          # noqa: E402
from offline_llm.fakechat import FakeChat                 # noqa: E402
from offline_llm.server import FakeServer                 # noqa: E402

OLD_REPLY = json.dumps({"urgent": True, "reason": "site is down", "confidence": 0.9})
NEW_REPLY = json.dumps({"urgent": True, "reason": "site is down", "confidence": 0.9, "team": "technical"})


def old_rules_answer(text, system, tools):
    """A scripted model that only ever learned the old three-field reply."""
    return [{"type": "text", "text": OLD_REPLY}], "end_turn"


def team_aware_answer(text, system, tools):
    """A scripted model that adds 'team' once the feedback asks for it (hand-written rule, as in scenarios.py)."""
    reply = NEW_REPLY if re.search(r"team", text, re.I) else OLD_REPLY
    return [{"type": "text", "text": reply}], "end_turn"


class OldPuppet(FakeChat):
    def __init__(self):
        super().__init__(name="fake-ticket-assistant", max_context_tokens=2000,
                         rules=[(r"\bjson\b", old_rules_answer)])


class TeamPuppet(FakeChat):
    def __init__(self):
        super().__init__(name="fake-ticket-assistant", max_context_tokens=2000,
                         rules=[(r"\bjson\b", team_aware_answer)])


# The extended contract: a required enum field, and confidence still checked for type, range and finiteness.
class Triage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    urgent: bool
    reason: str
    confidence: float = Field(ge=0.0, le=1.0, allow_inf_nan=False)
    team: Literal["billing", "technical", "account"]


SYSTEM = ('You triage support tickets. Reply with JSON: {"urgent": bool, "reason": str, "confidence": number, '
          '"team": "billing" | "technical" | "account"}.')


def feedback(error):
    return f"Your reply did not satisfy the contract: {error}. Try again and reply with only JSON."


def triage(client, user_message, max_attempts=3):
    messages = [{"role": "user", "content": user_message}]
    log = []
    for attempt in range(1, max_attempts + 1):
        r = client.messages.create(model="<model-id>", max_tokens=128, system=SYSTEM, messages=messages)
        text = r.content[0].text
        try:
            return Triage.model_validate(json.loads(text)), attempt, log + [f"attempt {attempt}: validated OK"]
        except ValidationError as e:
            error = "; ".join(f"{x['loc'][0]}: {x['msg']} [{x['type']}]" for x in e.errors())
        log.append(f"attempt {attempt}: rejected ({error})")
        messages += [{"role": "assistant", "content": text}, {"role": "user", "content": feedback(error)}]
    raise RuntimeError(f"no valid reply after {max_attempts} attempts: {log[-1]}")


def main():
    print("The extended contract adds one required field; the stand-in has not changed.")
    with FakeServer(model=OldPuppet()) as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)
        print("\nPart 1: the stand-in can only produce the old reply - the loop ends honestly:")
        try:
            triage(client, "reply with json for: the site is down")
        except RuntimeError as e:
            print(f"  {e}")
        print("  (the feedback names the missing field, but the script behind the stand-in cannot act on it;")
        print("   nothing in the loop can fix that - the right moves are: fix the prompt/schema mismatch, or")
        print("   fall back to human routing. Silently swallowing the error would be the wrong move.)")

    print("\nPart 2: a stand-in whose script DOES add the field when asked - the same loop recovers:")
    with FakeServer(model=TeamPuppet()) as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)
        parsed, attempts, log = triage(client, "reply with json for: the site is down")
        for line in log:
            print(f"  {line}")
        print(f"  {parsed}   (attempts: {attempts})")

    print("\nPart 3: the contract as JSON Schema (the Literal turned into an enum a server can check):")
    print("  " + json.dumps(Triage.model_json_schema()))
    print("\nAnd the field no schema can pin down: 'confidence' is 0.9 for every ticket (scripted constant),")
    print("  so 'confidence > 0.5' passes for everything. Calibration of a real model is not demonstrated offline.")


if __name__ == "__main__":
    main()
