"""mcp2_a2a_objects: the REAL a2a-sdk types, offline. A2A's five core objects are Agent
Card, Task, Message, Part, Artifact; this script builds an Agent Card, a Message and a
Task with the installed SDK's own classes and prints them as the JSON that goes over the
wire (protobuf MessageToDict, camelCase keys). No server is started. Run from examples/m14."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a2a.types as t                                                # noqa: E402
from google.protobuf.json_format import MessageToDict               # noqa: E402

# MEASURED on the installed SDK (a2a-sdk 1.4.1): the task states it defines
STATES = [n.replace("TASK_STATE_", "") for n, _ in t.TaskState.items() if n != "TASK_STATE_UNSPECIFIED"]
print("TaskState members :", STATES)
print("Role members      :", [n.replace("ROLE_", "") for n, _ in t.Role.items() if n != "ROLE_UNSPECIFIED"])

card = t.AgentCard(
    name="meridian-researcher",
    description="Looks up answers in the Meridian help centre",
    version="1.0.0",
    skills=[t.AgentSkill(id="kb-search", name="search", description="BM25 search of the help centre", tags=["search"])],
    capabilities=t.AgentCapabilities(streaming=False),
    default_input_modes=["text"], default_output_modes=["text"])

message = t.Message(message_id="m-1", role=t.Role.ROLE_USER,
                    parts=[t.Part(text="Which plans allow API access?")])

task = t.Task(id="task-42", context_id="ctx-7", status=t.TaskStatus(state=t.TaskState.TASK_STATE_SUBMITTED))

print("\nAgent Card (JSON over the wire):")
print(" ", json.dumps(MessageToDict(card), sort_keys=True))
print("Message:")
print(" ", json.dumps(MessageToDict(message), sort_keys=True))
print("Task:")
print(" ", json.dumps(MessageToDict(task), sort_keys=True))
print("\nartifact fields :", [f.name for f in t.Artifact.DESCRIPTOR.fields])
print("part fields     :", [f.name for f in t.Part.DESCRIPTOR.fields])
