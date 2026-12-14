import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents import tools

failed_text, failed = tools.call_tool("calculator", {"expression": "8/0"})
print("first failure:", failed_text)
reflection = "The denominator was zero; use a nonzero denominator."
print("reflection:", reflection)
result, retry_failed = tools.call_tool("calculator", {"expression": "8/2"})
print("retry:", result, "failed=", retry_failed)
assert failed and not retry_failed and result == "4.0"
tools.reset()
