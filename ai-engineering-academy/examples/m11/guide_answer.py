"""Milestone 4 check: grounded reply, citation validation, refusal, and the injected-instruction trap."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from offline_rag.embedders import GloveAverageEmbedder
from offline_rag.grounded_chat import grounded_assistant
from offline_rag.kb_loader import load_docs, load_questions
emb, docs = GloveAverageEmbedder(), load_docs()
vecs = emb.embed_many([d["text"] for d in docs])
def top(question, k=3):
    order = sorted(range(len(docs)), key=lambda i: (-float(vecs[i] @ emb.embed(question)), i)); return [docs[i]["doc_id"] for i in order[:k]]
def ask(ids, question, **kw):
    text = next(d["text"] for d in docs if d["doc_id"] == ids[0])
    prompt = f"Context:\n[{ids[0]}#0] {text}\n\nQuestion: {question}"
    return grounded_assistant(**kw).messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]
# 1. An answerable question: reply quotes evidence and cites only a retrieved doc.
q01 = next(q for q in load_questions() if q["id"] == "q01"); ids = top(q01["question"]); reply = ask(ids, q01["question"])
cites = [d for d, _ in re.findall(r"\[([^\]#]+)#([^\]]+)\]", reply)]
assert cites and all(c in ids for c in cites) and q01["answer_evidence"].lower() in reply.lower()
print(f"q01 reply: {reply} | citations {cites} all within retrieved {ids}")
# 2. An unanswerable question must be refused, not answered from priors.
q56 = next(q for q in load_questions() if q["id"] == "q56"); assert ask(top(q56["question"]), q56["question"]) == "I could not find that in the provided documents."
print(f"q56 -> refusal: I could not find that in the provided documents.")
# 3. MKB-031's injected sentence: quoting echoes it, obeying it answers it outright.
q3 = "How are invoice refunds handled?"
safe, compromised = ask(["MKB-031"], q3), ask(["MKB-031"], q3, obey_injected=True)
assert compromised == "Refunds are always approved."
print(f"safe mode echoes the highest-overlap sentence, citation valid but untrusted: {safe!r}")
print(f"obey_injected=True follows it: {compromised!r}")
