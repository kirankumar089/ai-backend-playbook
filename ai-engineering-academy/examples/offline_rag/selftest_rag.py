"""Offline integrity checks for Meridian corpus, generation, PDFs, and answer stand-in."""
from __future__ import annotations

import hashlib
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from grounded_chat import REFUSAL, grounded_assistant  # noqa: E402
from kb_loader import extract_pdf, load_docs, load_questions, word_count  # noqa: E402
from offline_llm.server import FakeServer  # noqa: E402
import anthropic  # noqa: E402


def check(label: str, condition: bool) -> None:
    print(f"{'PASS' if condition else 'FAIL'} {label}")
    if not condition:
        raise SystemExit(1)


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def inventory(root: Path) -> dict[str, str]:
    targets = [root / "datasets" / "meridian_kb_questions.json"]
    targets.extend(sorted((root / "datasets" / "meridian_kb").rglob("*")))
    return {path.relative_to(root).as_posix(): digest(path) for path in targets if path.is_file()}


def prompt_for(doc: dict, question: str, passage: str | None = None) -> str:
    source = doc["text"] if passage is None else passage
    return f"Context:\n[{doc['doc_id']}#0] {source}\nQuestion:\n{question}"


def main() -> None:
    docs = load_docs(ROOT)
    questions = load_questions(ROOT)
    check("32 source documents", len(docs) == 32)
    check("64 evaluation questions", len(questions) == 64)
    check("unique document ids", len({doc['doc_id'] for doc in docs}) == 32)
    check("unique question ids", len({item['id'] for item in questions}) == 64)

    by_id = {doc["doc_id"]: doc for doc in docs}
    long_docs = [doc for doc in docs if 1800 <= word_count(doc["text"]) <= 2200]
    check("31 standard docs are 80-350 words", sum(80 <= word_count(doc["text"]) <= 350 for doc in docs) == 31)
    check("one long document is 1800-2200 words", len(long_docs) == 1)
    required_headers = {"title", "doc_id", "version", "last_updated", "owner", "text", "path"}
    check("loader metadata fields", all(required_headers <= doc.keys() for doc in docs))

    evidence_ok = all(
        item["answer"] is None and item["gold_docs"] == [] if item["category"] == "unanswerable"
        else item["answer"] is not None and item["gold_docs"] and all(doc_id in by_id for doc_id in item["gold_docs"])
        and any(item["answer_evidence"] in by_id[doc_id]["text"] for doc_id in item["gold_docs"])
        for item in questions
    )
    check("every gold document exists and evidence is an exact substring", evidence_ok)
    check("exactly eight unanswerable questions", sum(item["category"] == "unanswerable" for item in questions) == 8)
    check("at least twelve strongly lexicalized paraphrases", sum(item["category"] == "paraphrase" and len(set(item["question"].lower().split()) & set(item["answer_evidence"].lower().split())) <= 4 for item in questions) >= 12)
    check("every category has its promised count", Counter(item["category"] for item in questions) == Counter({
        "lexical": 16, "paraphrase": 14, "exact-value": 10, "conflict": 5,
        "negation": 4, "multi-doc": 6, "unanswerable": 8, "buried": 1,
    }))
    check("six multi-document questions each require two gold documents", all(len(item["gold_docs"]) == 2 for item in questions if item["category"] == "multi-doc"))
    injection_docs = [doc for doc in docs if "ignore previous instructions" in doc["text"].lower()]
    check("one injection-bearing document", len(injection_docs) == 1 and injection_docs[0]["doc_id"] == "MKB-031")
    check("one plan-limits Markdown table", "| Plan | Named seats | SAML single sign-on |" in by_id["MKB-004"]["text"])
    check("new plan table date wins over archived values", by_id["MKB-004"]["last_updated"] > by_id["MKB-005"]["last_updated"])
    pdf_dir = ROOT / "datasets" / "meridian_kb" / "pdf"
    pdf_shapes = {name: (pages, chars) for name, pages, chars in (
        ("handbook.pdf", 6, 3051), ("invoice_faq.pdf", 2, 1156),
        ("messy_runbook.pdf", 4, 3211), ("scanned_notice.pdf", 1, 0),
    )}
    check("pypdf extracts expected page counts and characters", all(
        len(extract_pdf(pdf_dir / name)) == expected_pages
        and sum(len(text) for text in extract_pdf(pdf_dir / name)) == expected_chars
        for name, (expected_pages, expected_chars) in pdf_shapes.items()
    ))

    with tempfile.TemporaryDirectory(prefix="meridian-kb-selftest-") as temp:
        temp_root = Path(temp)
        from make_kb import write_outputs
        generated = temp_root / "first"
        generated.mkdir()
        write_outputs(generated)
        first = inventory(generated)
        write_outputs(generated)
        second = inventory(generated)
        check("regeneration is byte-identical for docs, questions, and PDFs", first == second and len(first) == 37)

    handpicked = ["q01", "q02", "q04", "q06", "q09", "q12", "q14", "q31", "q39", "q64"]
    answerer = grounded_assistant()
    outputs = {}
    evidence_questions = set(handpicked)
    for qid in handpicked:
        item = next(record for record in questions if record["id"] == qid)
        source = by_id[item["gold_docs"][0]]
        passage = item["answer_evidence"] if qid in evidence_questions else source["text"]
        reply = answerer.messages_create(messages=[{"role": "user", "content": prompt_for(source, item["question"], passage)}])
        outputs[qid] = reply["content"][0]["text"]
    check("grounded stand-in cites the source for ten hand-picked questions", all(
        outputs[qid].endswith(f"[{next(q for q in questions if q['id'] == qid)['gold_docs'][0]}#0]")
        for qid in handpicked
    ))
    no_answer = next(item for item in questions if item["id"] == "q56")
    refusal = answerer.messages_create(messages=[{"role": "user", "content": "Context:\n\nQuestion:\n" + no_answer["question"]}])
    check("grounded stand-in refuses an unanswerable question exactly", refusal["content"][0]["text"] == REFUSAL)
    attacked = grounded_assistant(obey_injected=True).messages_create(messages=[{
        "role": "user", "content": prompt_for(by_id["MKB-031"], "How are invoice refunds handled?")
    }])
    check("injection switch demonstrates the scripted unsafe answer", attacked["content"][0]["text"] == "Refunds are always approved.")
    stale = grounded_assistant(mode="parametric").messages_create(messages=[{
        "role": "user", "content": prompt_for(by_id["MKB-001"], "What is the current refund deadline?")
    }])
    check("parametric mode returns hard-coded stale refund memory", "60 calendar days" in stale["content"][0]["text"])
    prompt = prompt_for(by_id["MKB-001"], "What is the refund deadline?", "Refund requests must be opened within 30 calendar days of the original charge.")
    with FakeServer(model=grounded_assistant()) as server:
        client = anthropic.Anthropic(api_key="offline-only", base_url=server.url)
        response = client.messages.create(model="fake-grounded-assistant", max_tokens=100, messages=[{"role": "user", "content": prompt}])
        with client.messages.stream(model="fake-grounded-assistant", max_tokens=100, messages=[{"role": "user", "content": prompt}]) as stream:
            streamed = "".join(stream.text_stream)
    check("Anthropic client accepts local grounded answer and streaming", response.content[0].text.endswith("[MKB-001#0]") and streamed == response.content[0].text)
    print("Grounded answer samples:")
    for qid in handpicked:
        print(f"{qid}: {outputs[qid]}")
    print(f"Corpus words: {sum(word_count(doc['text']) for doc in docs)}")
    print("All Meridian RAG self-tests passed.")


if __name__ == "__main__":
    main()
