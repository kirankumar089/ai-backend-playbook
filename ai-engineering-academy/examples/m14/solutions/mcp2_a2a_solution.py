"""Reference solution for the A2A exercise: (1) drive the task simulation through the
AUTH_REQUIRED states, (2) build a second Agent Card and an AGENT-role Message with the
real SDK types. No A2A server or client is run. Run from solutions/."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import a2a.types as t                                                # noqa: E402
from google.protobuf.json_format import MessageToDict               # noqa: E402

LEGAL = {"SUBMITTED": {"WORKING", "REJECTED", "CANCELED"},
         "WORKING": {"COMPLETED", "FAILED", "CANCELED", "INPUT_REQUIRED", "AUTH_REQUIRED"},
         "INPUT_REQUIRED": {"WORKING", "CANCELED"}, "AUTH_REQUIRED": {"WORKING", "CANCELED"},
         "COMPLETED": set(), "FAILED": set(), "CANCELED": set(), "REJECTED": set()}


def drive(path):
    state, log = "SUBMITTED", []
    for nxt, why in path:
        if nxt not in LEGAL[state]:
            raise ValueError("%s -> %s is not legal (%s)" % (state, nxt, why))
        log.append("%s -> %s (%s)" % (state, nxt, why))
        state = nxt
    return log


path = [("WORKING", "agent starts"), ("AUTH_REQUIRED", "caller has no valid credentials for this skill"),
        ("WORKING", "caller re-authenticated"), ("COMPLETED", "artifact produced")]
print("auth-required path:")
for line in drive(path):
    print(" ", line)
try:
    drive([("WORKING", "start"), ("COMPLETED", "finish without the artifact step")])
except ValueError as e:
    print("illegal shortcut: %s" % e)

card = t.AgentCard(name="meridian-triage", description="Sorts tickets into urgent and not urgent",
                   version="1.0.0", skills=[t.AgentSkill(id="triage", name="classify", description="Classify a ticket", tags=["triage"])],
                   capabilities=t.AgentCapabilities(streaming=False), default_input_modes=["text"], default_output_modes=["text"])
reply = t.Message(message_id="m-2", role=t.Role.ROLE_AGENT, parts=[t.Part(text="T-00001 is urgent: customers cannot pay.")])
print("second Agent Card name :", card.name)
print("AGENT-role Message     :", json.dumps(MessageToDict(reply), sort_keys=True))
