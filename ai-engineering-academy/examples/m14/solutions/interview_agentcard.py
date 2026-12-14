"""Interview exercise 6: build an Agent Card with the real SDK types and print it as the
JSON that goes over the wire. No A2A server or client is run."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import a2a.types as t                                                # noqa: E402
from google.protobuf.json_format import MessageToDict               # noqa: E402

card = t.AgentCard(
    name="meridian-triage",
    description="Sorts Meridian support tickets into urgent and not urgent",
    version="1.0.0",
    skills=[t.AgentSkill(id="classify", name="classify", description="Classify one ticket", tags=["triage"])],
    capabilities=t.AgentCapabilities(streaming=False),
    default_input_modes=["text"], default_output_modes=["text"])
print(json.dumps(MessageToDict(card), sort_keys=True))
assert card.name == "meridian-triage" and card.skills[0].id == "classify"
