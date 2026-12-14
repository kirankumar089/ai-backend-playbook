"""Run the local stand-in server until you press Ctrl+C, so a separate program (such as the chatbot CLI) can talk to it.

    python examples/offline_llm/serve.py

It prints the address, for example http://127.0.0.1:54321. Nothing here leaves your own computer, and the replies are the
hand-written ones from scenarios.py, not a language model.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from offline_llm.server import FakeServer


def main():
    with FakeServer() as server:
        print(f"stand-in server listening on {server.url}  (Ctrl+C to stop)", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("stopped")


if __name__ == "__main__":
    main()
