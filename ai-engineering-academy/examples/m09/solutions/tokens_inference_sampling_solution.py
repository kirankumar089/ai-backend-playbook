"""Reference solution: compare deterministic toy generation settings."""
import random
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.toylm import make_model


def main():
    model = make_model()
    for label, kwargs in (("greedy", {"temperature": 0}), ("top-k", {"top_k": 3}), ("top-p", {"top_p": 0.5})):
        print(f"{label}: {model.generate(random.Random(41), prompt='the', max_tokens=10, **kwargs)}")


if __name__ == "__main__":
    main()
