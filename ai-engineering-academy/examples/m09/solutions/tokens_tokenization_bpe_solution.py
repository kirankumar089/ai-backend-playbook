"""Reference solution: inspect subword pieces for new words, code and spacing."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "examples"))
from tokenizers import Tokenizer


def main():
    tokenizer = Tokenizer.from_file(str(ROOT / "examples" / "m09" / "data" / "gpt2_tokenizer.json"))
    for text in ("MeridianTicketId", "def parse_retry(value):", "Bonjour tout le monde", " down", "down"):
        encoded = tokenizer.encode(text)
        print(f"{text!r}: {len(encoded.ids)} tokens; {' | '.join(ascii(piece) for piece in encoded.tokens)}")


if __name__ == "__main__":
    main()
