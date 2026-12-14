"""Offline arithmetic about model files; no model downloads or provider calls."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.fakechat import FakeChat


def main():
    print("offline decision dimensions:")
    for route, control, data, dependencies in [
        ("open weights", "numbers can be inspected and hosted by you", "can potentially stay on your machine", "file storage, hardware, operations, licence review"),
        ("proprietary API", "provider controls the model; you integrate through an API", "request leaves your process unless the deployment says otherwise", "network, credentials, provider terms, recurring usage cost"),
    ]:
        print(f"{route}: control={control}; data consideration={data}; operational dependencies={dependencies}")
    bytes_on_hub = 548_105_171
    print(f"GPT-2 weights file arithmetic: {bytes_on_hub} bytes / 4 bytes per float32 value = {bytes_on_hub // 4} values (roughly 137 million by decimal arithmetic)")
    print("This division does not establish GPT-2's parameter count; headers and format details also matter.")
    chat = FakeChat(max_context_tokens=5)
    reply = chat.messages_create(messages=[{"role": "user", "content": "help " * 20}])
    print(f"stand-in context limit demonstration: {reply['type']} ({reply['error']['message']})")
    print("A model card is documentation to inspect for intended use, evaluation and limitations; it is not a guarantee.")


if __name__ == "__main__":
    main()
