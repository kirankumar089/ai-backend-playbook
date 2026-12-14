"""Reference solution: the shared lookup with an invalid id and a valid id."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline_agents import tools as T


def main():
    try:
        T.lookup_ticket("bad-id")
    except T.ToolError:
        print("bad id rejected")
    record = T.lookup_ticket("T-00001")
    assert record["status"] == "closed"
    print("valid id", record["status"], record["priority"])


if __name__ == "__main__":
    main()
