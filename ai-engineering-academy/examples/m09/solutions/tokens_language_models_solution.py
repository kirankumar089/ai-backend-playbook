"""Extra runnable reference solutions for the Module 9 tokens lessons."""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.toylm import make_model


def main():
    model = make_model()
    print("Exercise: predict the likeliest next token after 'the' by hand.")
    print("  answer: export; compare the printed counts in tokens_language_models.py")
    print("Exercise: run three independent samples with a fixed seed family.")
    for seed in (2, 7, 11):
        print(f"  seed {seed}: {model.generate(random.Random(seed), prompt='the', max_tokens=8)}")


if __name__ == "__main__":
    main()
