"""Reference solution: compare local-file and API deployment constraints."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.fakechat import FakeChat


def main():
    path_bytes = 548_105_171
    print(f"GPT-2 file arithmetic: {path_bytes} bytes / 4 = {path_bytes // 4} float32-sized values")
    model = FakeChat(max_context_tokens=12)
    result = model.messages_create(messages=[{"role": "user", "content": "help " * 20}])
    print(f"offline context-budget test: {result['type']}")
    print("Decision: choose by data-handling constraints, operational ownership, licence and measured workload needs.")


if __name__ == "__main__":
    main()
