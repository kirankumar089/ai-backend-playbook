"""Compare readable from-scratch BPE and the saved real GPT-2 tokenizer, offline."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples"))
from offline_llm.tokenizer_bpe import encode_word, learn_bpe, word_frequencies

from tokenizers import Tokenizer

CASES = {
    "ticket": "The whole site is down, and customers cannot pay!",
    "code": "def retry_request(delay_seconds): return response.status_code == 503",
    "non_English": "Bonjour, le paiement ne fonctionne pas.",
    "long_number": "Ticket 12345678901234567890 failed",
}


def main():
    tickets = ["low low lower newest", "newer wider lowest", "the whole site is down"]
    merges, _ = learn_bpe(word_frequencies(tickets), 8)
    print("Small hand-check BPE training corpus; learned merges:")
    for left, right in merges:
        print(f"  {left}+{right} -> {left}{right}")
    print("unseen 'lowest' with the learned rules:", " | ".join(encode_word("lowest", merges)))

    path = ROOT / "examples" / "m09" / "data" / "gpt2_tokenizer.json"
    tokenizer = Tokenizer.from_file(str(path))
    print("saved GPT-2 tokenizer; offline comparisons:")
    for name, text in CASES.items():
        enc = tokenizer.encode(text)
        print(f"{name}: {len(text.split())} whitespace words, {len(enc.ids)} tokens")
        print("  pieces:", " | ".join(ascii(piece) for piece in enc.tokens))
        print("  ids:", enc.ids)
    for text in ("down", " down"):
        enc = tokenizer.encode(text)
        print(f"leading-space comparison {text!r}: {len(enc.ids)} tokens; pieces: {' | '.join(ascii(piece) for piece in enc.tokens)}; ids: {enc.ids}")
    print(f"vocabulary size: {tokenizer.get_vocab_size()}")
    print("special token example: the tokenizer configuration defines an end-of-text token; ordinary text here does not insert it automatically.")


if __name__ == "__main__":
    main()
