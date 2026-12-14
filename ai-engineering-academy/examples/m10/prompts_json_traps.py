"""
Module 10 / Lesson "structured-outputs": the traps in parsing model output as JSON, before any schema is checked.

Each printed line was produced by running this script; the lesson quotes the interesting ones. The punchline of the
last section: eval() EXECUTES whatever it is given (that is its job), so it must never touch model output;
json.loads only parses data, and refuses to run code.

Run from examples/m10:  python prompts_json_traps.py     (offline; no key)
"""
import json
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Confidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confidence: float = Field(ge=0.0, le=1.0, allow_inf_nan=False)


def probe(label, raw):
    try:
        data = json.loads(raw)
        print(f"  {label:<34} json.loads OK   -> {data!r}")
        return data
    except json.JSONDecodeError as e:
        print(f"  {label:<34} JSONDecodeError: {e.msg} (line {e.lineno}, column {e.colno})")
        return None


def refuse_constant(name):
    raise ValueError(f"not a JSON number: {name}")


def main():
    print("A) json.loads accepts several things that are NOT valid JSON. The Python docs say the module")
    print("   'does not comply with the RFC in a strict fashion': the RFC's number grammar has no NaN or Infinity.")
    probe("NaN literal", '{"urgent": true, "confidence": NaN}')
    probe("Infinity literal", '{"urgent": true, "confidence": Infinity}')
    print("  The module has a hook for exactly this: parse_constant, called with 'NaN'/'Infinity'/'-Infinity'.")
    try:
        json.loads('{"urgent": true, "confidence": NaN}', parse_constant=refuse_constant)
    except ValueError as e:
        print(f"  with parse_constant=refuse_constant it rejects them: {e}")

    print("\nB) Things that look like JSON to a person but are rejected:")
    probe("trailing comma", '{"urgent": true, "reason": "down",}')
    probe("single quotes", "{'urgent': true}")
    probe("unquoted key", '{urgent: true}')
    probe("trailing words after the object", '{"urgent": true} hope this helps')

    print("\nC) Things that parse but are not what they look like:")
    d = probe("duplicate keys", '{"urgent": false, "urgent": true, "reason": "x", "confidence": 0.5}')
    print(f"     the value that survives is the LAST one: urgent={d['urgent']}")
    print("     and python's repr prints True (a bool), not the string \"true\" a JSON document contains")

    print("\nD) pydantic can catch what json.loads accepts. NaN is a number here, which is exactly the problem:")
    for raw, label in [('{"confidence": NaN}', "NaN (accepted by json.loads)"),
                       ('{"confidence": Infinity}', "Infinity (accepted by json.loads)"),
                       ('{"confidence": 1.5}', "1.5 (in range 0..1)"),
                       ('{"confidence": -0.2}', "-0.2 (below the range)")]:
        try:
            m = Confidence.model_validate(json.loads(raw))
            print(f"  {label:<42} accepted, confidence={m.confidence}")
        except ValidationError as e:
            err = e.errors()[0]
            print(f"  {label:<42} rejected: {err['msg']} [{err['type']}]")

    print("\nE) eval() runs code; json.loads never does. The same text, both ways:")
    text = "__import__('sys').platform"
    print(f"  text = {text!r}")
    print(f"  eval(text)          -> {eval(text)!r}   <- arbitrary Python ran")
    try:
        json.loads(text)
    except json.JSONDecodeError as e:
        print(f"  json.loads(text)    -> JSONDecodeError: {e.msg} (the parser refuses, nothing ran)")


if __name__ == "__main__":
    main()
