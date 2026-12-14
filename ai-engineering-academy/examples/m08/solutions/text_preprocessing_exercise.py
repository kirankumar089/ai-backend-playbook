"""Reference solution: inspect negation loss and stemming-added keyword hits."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nltk.stem import PorterStemmer

from text_preprocessing import STOP_WORDS, normalize, read_tickets, tokenize


def main():
    positive = "service working"
    negative = "service not working"
    bad_stop_words = STOP_WORDS | {"not"}
    positive_after_bad_filter = [
        token for token in tokenize(positive.casefold()) if token not in bad_stop_words
    ]
    negative_after_bad_filter = [
        token for token in tokenize(negative.casefold()) if token not in bad_stop_words
    ]
    print("bad stop list makes positive and negative identical:",
          positive_after_bad_filter == negative_after_bad_filter)
    print("bad-filtered positive:", positive_after_bad_filter)
    print("bad-filtered negative:", negative_after_bad_filter)

    stemmer = PorterStemmer()
    literal_hits = set()
    stemmed_hits = set()
    by_id = {}
    for row in read_tickets():
        by_id[row["id"]] = row["text"]
        words = normalize(row["text"])
        if "thanks" in words:
            literal_hits.add(row["id"])
        if stemmer.stem("thanks") in {stemmer.stem(word) for word in words}:
            stemmed_hits.add(row["id"])

    extra = sorted(stemmed_hits - literal_hits)
    print("literal 'thanks' hits:", len(literal_hits))
    print("stemmed 'thanks' hits:", len(stemmed_hits))
    print("extra tickets from merging thank/thanks:", len(extra))
    for ticket_id in extra[:2]:
        print("extra example:", ticket_id, ascii(by_id[ticket_id]))


if __name__ == "__main__":
    main()
