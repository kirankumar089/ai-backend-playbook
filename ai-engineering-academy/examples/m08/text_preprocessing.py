"""Offline text cleanup and small measured effects on the synthetic tickets."""
import csv
import re
from collections import defaultdict
from pathlib import Path

from nltk.stem import PorterStemmer

DATA = Path(__file__).resolve().parents[2] / "datasets" / "tickets_synthetic.csv"
TOKEN_PATTERN = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", flags=re.UNICODE)
STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from", "i", "in", "is", "it", "of", "on", "or", "the", "to", "was", "were", "with"}
# A deliberately tiny teaching dictionary, not a general-purpose lemmatiser.
LEMMA = {
    "invoices": "invoice", "payments": "payment", "customers": "customer",
    "issues": "issue", "errors": "error", "failed": "fail", "failing": "fail",
    "fixed": "fix", "fixes": "fix", "logs": "log", "users": "user",
    "boxes": "box", "mice": "mouse", "children": "child", "better": "good",
}


def tokenize(text):
    return TOKEN_PATTERN.findall(text)


def normalize(text, *, remove_stop_words=False, stem=False, lemmatize=False):
    tokens = [token.casefold() for token in tokenize(text)]
    if remove_stop_words:
        tokens = [token for token in tokens if token not in STOP_WORDS]
    if stem:
        stemmer = PorterStemmer()
        tokens = [stemmer.stem(token) for token in tokens]
    if lemmatize:
        tokens = [LEMMA.get(token, token) for token in tokens]
    return tokens


def read_tickets():
    with DATA.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    sample = "NOT working, customer’s invoices: Café!"
    print("regex tokens keep word pieces, split punctuation:", ascii(tokenize(sample)))
    print("lowercase and punctuation handled:", ascii(normalize(sample)))
    print("Unicode letters and curly apostrophe example:", ascii(tokenize(sample)))
    print("contraction example:", tokenize("can't sign in"))
    print("tiny dictionary examples:", [LEMMA.get(w, w) for w in ["invoices", "payments", "mice", "better"]])
    stemmer = PorterStemmer()
    print("Porter stem examples:", [(word, stemmer.stem(word)) for word in ["invoice", "invoices", "customers", "running"]])
    positive = "service working"
    negative = "service not working"
    print("safe stop list removes not:", "not" in STOP_WORDS)
    print("safe outputs preserve negation:", normalize(positive, remove_stop_words=True), normalize(negative, remove_stop_words=True))
    bad_stop_words = STOP_WORDS | {"not"}
    bad_positive = [t for t in tokenize(positive.casefold()) if t not in bad_stop_words]
    bad_negative = [t for t in tokenize(negative.casefold()) if t not in bad_stop_words]
    print("bad stop list removes not:", "not" in bad_stop_words)
    print("after bad stop removal positive == negative:", bad_positive, bad_negative, bad_positive == bad_negative)
    safe_stop_words = STOP_WORDS - {"not"}
    print("preserving not distinguishes negation:", [t for t in tokenize(positive.casefold()) if t not in safe_stop_words], [t for t in tokenize(negative.casefold()) if t not in safe_stop_words])

    rows = read_tickets()
    stages = [
        ("regex tokens, case kept", lambda text: tokenize(text)),
        ("lowercase", lambda text: normalize(text)),
        ("lowercase + stop list", lambda text: normalize(text, remove_stop_words=True)),
        ("lowercase + stop list + Porter", lambda text: normalize(text, remove_stop_words=True, stem=True)),
        ("lowercase + stop list + tiny lemma", lambda text: normalize(text, remove_stop_words=True, lemmatize=True)),
    ]
    print("synthetic ticket corpus: vocabulary sizes after transformations")
    for label, transform in stages:
        vocab = {word for row in rows for word in transform(row["text"])}
        print(f"{label}: {len(vocab)}")

    exact = set()
    stemmed = set()
    thank_without_thanks = set()
    for row in rows:
        words = normalize(row["text"])
        stems = {stemmer.stem(word) for word in words}
        if "thanks" in words:
            exact.add(row["id"])
        if stemmer.stem("thanks") in stems:
            stemmed.add(row["id"])
        if "thank" in words and "thanks" not in words:
            thank_without_thanks.add(row["id"])
    print("literal keyword 'thanks' ticket hits:", len(exact))
    print("stem keyword 'thanks' ticket hits:", len(stemmed))
    print("extra literal-query matches caused by thank/thanks merge:", len(stemmed - exact))
    print("extra matches contain the distinct token 'thank':", len(stemmed - exact) == len(thank_without_thanks))
    print("interpretation: these are false positives for an exact-literal query, not a semantic quality benchmark")


if __name__ == "__main__":
    main()
