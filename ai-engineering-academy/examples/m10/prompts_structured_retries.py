"""
Module 10 / Lesson "structured-outputs": the part that always works - parse, validate, retry with the error fed back.

Three things go wrong when you ask a model for JSON, and this script shows all three against the offline stand-in:
  1. valid JSON arrives        -> parse it, validate it with a pydantic model, use it;
  2. INVALID JSON arrives      -> the "broken" reply is missing its closing brace; json.loads raises, and a retry
                                  whose feedback quotes the error recovers on attempt 2;
  3. wrong-TYPED values arrive -> JSON that parses but breaks the schema; pydantic raises a ValidationError with
                                  the exact field and reason. We construct that reply ourselves (the stand-in never
                                  produces one), and show the loop completing when the stand-in answers again.
The wording trap is demonstrated on purpose: feedback containing the stand-in's trigger word ("broken") re-triggers
the broken reply, so the loop cannot recover - our own corrective message was the problem.

The stand-in is a hand-written script (JsonPuppet mirrors the reply rules of offline_llm/scenarios.py). Nothing
here shows what a real model does after seeing a validation error; that is said in the lesson.

Run from examples/m10:  python prompts_structured_retries.py     (offline; no key)
"""
import json
import re
import sys
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import anthropic                                          # noqa: E402
from offline_llm.fakechat import FakeChat                 # noqa: E402
from offline_llm.server import FakeServer                 # noqa: E402

VALID_REPLY = json.dumps({"urgent": True, "reason": "site is down", "confidence": 0.9})
BROKEN_REPLY = '{"urgent": true, "reason": "site is down"'    # the stand-in's deliberate bug: no closing brace


def json_reply(text, system, tools):
    return [{"type": "text", "text": BROKEN_REPLY if re.search(r"broken", text, re.I) else VALID_REPLY}], "end_turn"


def persona(text, system, tools):
    return [{"type": "text", "text": "This ticket looks urgent."}], "end_turn"


class JsonPuppet(FakeChat):
    """The scripted JSON model: a message containing 'json' gets JSON (broken if it also says 'broken')."""

    def __init__(self):
        super().__init__(name="fake-ticket-assistant", max_context_tokens=2000,
                         rules=[(r"\bjson\b", json_reply), (r"urgent|down|outage|cannot|help", persona)])


# The contract: what a triage answer must contain. extra='forbid' so an unexpected key is an error, not a shrug.
class Triage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    urgent: bool
    reason: str
    confidence: float = Field(ge=0.0, le=1.0, allow_inf_nan=False)   # NaN and Infinity are not probabilities


SYSTEM = 'You triage support tickets. Reply with JSON: {"urgent": bool, "reason": str, "confidence": number}.'


def feedback(error):
    # Wording matters: the stand-in reacts to the word "broken", so the feedback never uses it.
    return f"Your reply did not satisfy the contract: {error}. Try again and reply with only JSON."


def triage(client, user_message, max_attempts=3):
    """Ask for triage JSON; on any failure, feed the error back and retry. Returns (model, attempts, log)."""
    messages = [{"role": "user", "content": user_message}]
    log = []
    for attempt in range(1, max_attempts + 1):
        r = client.messages.create(model="<model-id>", max_tokens=128, system=SYSTEM, messages=messages)
        text = r.content[0].text
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            error = f"not valid JSON: {e.msg} (line {e.lineno}, column {e.colno})"
        else:
            try:
                return Triage.model_validate(data), attempt, log + [f"attempt {attempt}: validated OK"]
            except ValidationError as e:
                error = "; ".join(f"{x['loc'][0]}: {x['msg']} [{x['type']}]" for x in e.errors())
        log.append(f"attempt {attempt}: rejected ({error})")
        messages += [{"role": "assistant", "content": text}, {"role": "user", "content": feedback(error)}]
    raise RuntimeError(f"no valid reply after {max_attempts} attempts")


def main():
    with FakeServer(model=JsonPuppet()) as srv:
        client = anthropic.Anthropic(api_key="sk-offline-no-real-key", base_url=srv.url)

        print("1) A valid JSON reply, parsed and validated:")
        parsed, attempts, log = triage(client, "reply with json for: the site is down")
        for line in log:
            print(f"  {line}")
        print(f"  {parsed}   (attempts: {attempts})")

        print("\n2) The stand-in's broken reply (no closing brace), and the retry that recovers:")
        parsed, attempts, log = triage(client, "reply with broken json for: the site is down")
        for line in log:
            print(f"  {line}")
        print(f"  {parsed}   (attempts: {attempts})")

        print("\n3) The wording trap: feedback that says 'broken' re-triggers the broken reply:")
        messages = [{"role": "user", "content": "reply with broken json for: the site is down"}]
        r = client.messages.create(model="<model-id>", max_tokens=128, system=SYSTEM, messages=messages)
        bad_feedback = "Your reply was broken JSON. Try again."
        messages += [{"role": "assistant", "content": r.content[0].text}, {"role": "user", "content": bad_feedback}]
        r2 = client.messages.create(model="<model-id>", max_tokens=128, system=SYSTEM, messages=messages)
        print(f"  feedback sent: {bad_feedback!r}")
        print(f"  reply to it:   {r2.content[0].text!r}")
        print("  (still broken: our own corrective message carried the trigger word)")

        print("\n4) A reply with wrong-TYPED values (constructed here; it parses but breaks the schema):")
        wrong = json.dumps({"urgent": "maybe", "reason": 12, "confidence": "high"})
        print(f"  raw reply: {wrong}")
        try:
            Triage.model_validate(json.loads(wrong))
        except ValidationError as e:
            print(f"  pydantic raises {e.error_count()} validation error(s):")
            for line in str(e).splitlines():
                print(f"    {line}")
            first = e.errors()[0]
            error = f"{first['loc'][0]}: {first['msg']} [{first['type']}]"
        print(f"  feeding the first error back: {feedback(error)!r}")
        messages = [{"role": "user", "content": "reply with json for: the site is down"},
                    {"role": "assistant", "content": wrong},
                    {"role": "user", "content": feedback(error)}]
        r2 = client.messages.create(model="<model-id>", max_tokens=128, system=SYSTEM, messages=messages)
        print(f"  reply after feedback: {r2.content[0].text!r}")
        print(f"  validated: {Triage.model_validate(json.loads(r2.content[0].text))}")
        print("  (the stand-in simply returned its valid reply again; whether a REAL model corrects its")
        print("   types after seeing the error is model behaviour, not demonstrated offline)")

        print("\n5) The schema, as JSON Schema (the shape tool input_schema uses):")
        print("  " + json.dumps(Triage.model_json_schema()))

        print("\n6) 'confidence' from the stand-in is always 0.9, whatever the ticket:")
        for ticket in ["the site is down", "how do I reset my password"]:
            r = client.messages.create(model="<model-id>", max_tokens=128, system=SYSTEM,
                                       messages=[{"role": "user", "content": f"reply with json for: {ticket}"}])
            c = json.loads(r.content[0].text)["confidence"]
            print(f"  {ticket!r:<40} -> confidence {c}   (a scripted constant, not a calibrated probability)")


if __name__ == "__main__":
    main()
