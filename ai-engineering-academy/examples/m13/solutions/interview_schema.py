import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents import tools as T

schema = T.SCHEMA_BY_NAME["lookup_ticket"]["input_schema"]
assert schema["required"] == ["ticket_id"]
assert T.validate_args("lookup_ticket", {"ticket_id": "T-00001"}) is None
assert T.validate_args("lookup_ticket", {"id": "T-00001"})
print("schema and required-field validation PASS")
