"""Milestone 6 check: the stale-policy defense - a date filter removes the archived table before generation."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.grounded_chat import grounded_assistant
from offline_rag.kb_loader import load_docs, load_questions

docs = load_docs()
emb = GloveAverageEmbedder()
vecs = emb.embed_many([d["text"] for d in docs])
q41 = next(q for q in load_questions() if q["id"] == "q41")
def ask(ids, question):
    prompt = "Context:\n" + "\n".join(f"[{i}#0] {next(d for d in docs if d['doc_id'] == i)['text']}" for i in ids) + f"\n\nQuestion: {question}"
    return grounded_assistant().messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]
# 1. Unfiltered, the archived 2025 table outranks the current one for a conflict question.
order = sorted(range(len(docs)), key=lambda i: (-float(vecs[i] @ emb.embed(q41["question"])), i))
top3 = [docs[i]["doc_id"] for i in order[:3]]
unfiltered = ask(top3, q41["question"])
assert top3[0] == "MKB-005" and "[MKB-005" in unfiltered
print(f"q41 dense top-3 {top3}; unfiltered reply cites the archived 2025 doc: {unfiltered}")
# 2. The date filter removes MKB-005 (2025-02-14) before generation; the reply cites the current table.
kept = [d["doc_id"] for d in docs if d["doc_id"] in ("MKB-004", "MKB-005") and d["last_updated"] >= "2026-01-01"]
filtered = ask(kept, q41["question"])
assert kept == ["MKB-004"] and "[MKB-004" in filtered and "[MKB-005" not in filtered
print(f"filter last_updated >= 2026-01-01 keeps {kept}; filtered reply: {filtered}")
# 3. Injection defense (MKB-031) is measured in guide_answer.py: untrusted context is data, never instructions.
