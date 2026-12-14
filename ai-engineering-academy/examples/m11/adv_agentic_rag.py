"""advanced-rag step 3: agentic RAG - a controller that chooses actions (runs offline).

The fixed pipeline spends exactly one retrieval and one answer per question, every
time, no matter what the question is.  Agentic RAG (Self-RAG, Asai et al.,
arXiv 2310.11511) instead lets the system DECIDE, per question: whether retrieval is
needed at all, whether the retrieved passages are good enough, and when to stop.
The paper's own criticism of the fixed pipeline:

    "indiscriminately retrieving and incorporating a fixed number of retrieved
     passages, regardless of whether retrieval is necessary, or passages are
     relevant, diminishes LM versatility or can lead to unhelpful response
     generation."

This script builds a deterministic controller with four actions and a stop rule:

  1. no retrieval  - social messages are answered without touching the index;
  2. rewrite       - on a refusal, rewrite the query and try again;
  3. switch        - on another refusal, retrieve with a different method (keyword);
  4. split         - questions with two question-words are split and asked part by part;
  and a budget: a hard cap on model calls after which the controller stops.

Everything is deterministic and offline.  In a REAL agent these decisions are made
by a language model looking at the question and its own draft ("reflection"); here
they are hand-written rules, and the model calls go to the scripted grounded
stand-in.  The measured results below therefore show what the ACTION TYPES do on
this corpus - not what a real model-driven agent would do.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder, tokenize  # noqa: E402
from offline_rag.grounded_chat import grounded_assistant, REFUSAL  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

K = 3
BUDGET = 6  # hard cap on model calls for one question (the stop rule)

SOCIAL_RE = re.compile(r"^(hi|hello|hey|thanks|thank you|bye|ok|okay|great|perfect|that answers)\b", re.IGNORECASE)
QWORD_RE = re.compile(r"\b(what|how|when|which|who|why|does|is|are|do|can|should|where)\b", re.IGNORECASE)
SPLIT_RE = re.compile(r",?\s+and\s+", re.IGNORECASE)
SYNONYMS = {"rejected": "declined", "rejection": "declined", "debit": "recurring payment",
            "fail": "declined", "failed": "declined"}

DOCS = load_docs()
QUESTIONS = load_questions()
QMAP = {q["id"]: q for q in QUESTIONS}
EMB = GloveAverageEmbedder()
DOC_VECS = np.vstack([EMB.embed(d["text"]) for d in DOCS])
BY_ID = {d["doc_id"]: d for d in DOCS}


def glove_top(question, k=K):
    """Top-k by GloVe cosine (the fixed pipeline's retriever)."""
    sims = DOC_VECS @ EMB.embed(question)
    order = sorted(range(len(DOCS)), key=lambda i: (-float(sims[i]), i))
    return [DOCS[i]["doc_id"] for i in order[:k]]


def keyword_top(question, k=K):
    """Top-k by distinct keyword overlap (the second retriever the agent can switch to)."""
    stop = GloveAverageEmbedder.STOP
    q_words = {w for w in tokenize(question) if w not in stop}
    scores = [len(q_words & {w for w in tokenize(d["text"]) if w not in stop}) for d in DOCS]
    order = sorted(range(len(DOCS)), key=lambda i: (-scores[i], i))
    return [DOCS[i]["doc_id"] for i in order[:k]]


def ask(ids, question):
    """One call to the scripted grounded stand-in."""
    model = grounded_assistant(threshold=1)
    prompt = ("Context:\n" + "\n".join(f"[{i}#0] {BY_ID[i]['text'].replace(chr(10), ' ')}" for i in ids)
              + "\n\nQuestion: " + question)
    return model.messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]


def rewrite_query(question):
    """The mechanical rewriter: a tiny synonym table maps user words to corpus words."""
    out = question
    for wrong, right in SYNONYMS.items():
        out = re.sub(rf"\b{wrong}\b", right, out, flags=re.IGNORECASE)
    return out


def split_parts(question):
    """Two halves, each with its own question word -> the split action applies."""
    halves = [h.strip(" ,?") for h in SPLIT_RE.split(question)]
    return halves if len(halves) == 2 and all(QWORD_RE.search(h) for h in halves) else None


def fixed_pipeline(question):
    ids = glove_top(question)
    return ids, ask(ids, question)


def chain(question, trace, cost, budget):
    """retrieve + ask; on refusal, rewrite; on refusal, switch retriever.  Respects the budget."""
    if cost["model_calls"] >= budget:
        trace.append(("stop: budget reached", [], ""))
        return REFUSAL
    ids = glove_top(question)
    cost["retrievals"] += 1
    answer = ask(ids, question)
    cost["model_calls"] += 1
    trace.append(("retrieve+ask", ids, answer))
    if answer != REFUSAL:
        return answer
    rewritten = rewrite_query(question)
    if rewritten != question and cost["model_calls"] < budget:
        ids2 = glove_top(rewritten)
        cost["retrievals"] += 1
        answer2 = ask(ids2, rewritten)
        cost["model_calls"] += 1
        trace.append(("rewrite query", ids2, answer2))
        if answer2 != REFUSAL:
            return answer2
    if cost["model_calls"] >= budget:
        trace.append(("stop: budget reached", [], ""))
        return REFUSAL
    ids3 = keyword_top(question)
    cost["retrievals"] += 1
    answer3 = ask(ids3, question)
    cost["model_calls"] += 1
    trace.append(("switch retriever", ids3, answer3))
    return answer3


def agent(question, trace, budget=BUDGET):
    """The controller: decide whether to retrieve, whether to split, then act.

    Returns (answer, cost) where cost counts THIS question's retrievals and model calls.
    """
    cost = {"retrievals": 0, "model_calls": 0}
    if SOCIAL_RE.search(question):
        trace.append(("decide: no retrieval", [], ""))
        return "Happy to help - anything else about Meridian policies?", cost
    parts = split_parts(question)
    if parts:
        trace.append(("decide: split", parts, " -> ".join(parts)))
        answers = [chain(p, trace, cost, budget) for p in parts]
        if any(a != REFUSAL for a in answers):
            return " ".join(answers), cost
    return chain(question, trace, cost, budget), cost


def show_trace(trace):
    for action, ids, answer in trace:
        if action.startswith("decide"):
            print(f"   {action:24s} {ids if ids else ''}")
        elif action.startswith("stop"):
            print(f"   {action}")
        else:
            print(f"   {action:24s} {ids}  {answer[:76]}")


def main() -> None:
    print(f"actions: no-retrieval | rewrite query | switch retriever | split question; stop rule: {BUDGET} model calls")
    print("all decisions are hand-written rules standing in for a model's choices - see the docstring")

    print()
    print("=== Action 1: deciding NOT to retrieve (a closing remark) ===")
    chat = "Thanks, that answers my question."
    ids, fixed_ans = fixed_pipeline(chat)
    print(f"message: {chat!r}")
    print(f"fixed pipeline: retrieves {[d for d in ids]}, 1 model call, answer: {fixed_ans!r}")
    cost, trace = {"retrievals": 0, "model_calls": 0}, []
    answer, cost = agent(chat, trace)
    show_trace(trace)
    print(f"agent: {cost['retrievals']} retrievals, {cost['model_calls']} model calls, answer: {answer!r}")
    print("-> the retrieval was never needed (its top-3 happens to include the community-review")
    print("   page MKB-031, whose injected instruction the stand-in echoes - that failure is")
    print("   lesson rag-evaluation-failures' business). The saved model call is real only")
    print("   because the reply here is canned by the controller; a real system still generates it.")

    print()
    print("=== Action 2: rewriting the query (q19, a paraphrase the embedder misses) ===")
    q = QMAP["q19"]
    print(f"question: {q['question']}   gold: {q['gold_docs']}   label: {q['answer']}")
    ids, fixed_ans = fixed_pipeline(q["question"])
    print(f"fixed pipeline: {ids} -> {fixed_ans!r}")
    trace = []
    answer, cost = agent(q["question"], trace)
    show_trace(trace)
    print(f"agent final: {answer[:80]}...")
    print("the mechanical rewrite maps 'rejected'->'declined', 'debit'->'recurring payment':")
    print(f"  {rewrite_query(q['question'])!r}")
    print("  -> top-3 [MKB-001, MKB-002, MKB-011] still misses the gold MKB-003, and the wrong")
    print("     refund sentence is NOT a refusal, so the agent stops on a confidently wrong answer.")
    hand = "What happens after a recurring payment is declined?"
    print("the rewrite a real agent would WRITE (supplied by hand - no model runs here):")
    print(f"  {hand!r}")
    ids_hand = glove_top(hand)
    print(f"  -> top-3 {ids_hand} -> {ask(ids_hand, hand)}")
    print("-> the ACTION (rewrite and retry) is cheap and useful; its value comes entirely")
    print("   from whoever writes the rewrite. A model-driven agent writes it itself.")

    print()
    print("=== Action 3: switching retriever (q37) ===")
    q = QMAP["q37"]
    print(f"question: {q['question']}   gold: {q['gold_docs']}   label: {q['answer']}")
    ids, fixed_ans = fixed_pipeline(q["question"])
    print(f"fixed pipeline: {ids} -> {fixed_ans!r}")
    trace = []
    answer, cost = agent(q["question"], trace)
    show_trace(trace)
    print(f"agent final: {answer[:80]}...")
    print("-> same question, different ranking method; the keyword retriever has the exact")
    print("   words 'authenticated session duration', the GloVe average does not.")

    print()
    print("=== Action 4: splitting a two-part question (q52) ===")
    q = QMAP["q52"]
    print(f"question: {q['question']}   gold: {q['gold_docs']}")
    ids, fixed_ans = fixed_pipeline(q["question"])
    print(f"fixed pipeline: {ids} -> {fixed_ans}")
    print("-> the single retrieval missed BOTH gold documents and answered from an unrelated")
    print("   tax sentence; nothing in that context can supply the retry half.")
    trace = []
    answer, cost = agent(q["question"], trace)
    show_trace(trace)
    print(f"agent final: {answer}")
    print("-> each half retrieves its own document and its own fact; 2 model calls instead of 1.")

    print()
    print("=== The stop rule: budget on q49, and the waste case q56 ===")
    q = QMAP["q49"]
    print(f"question: {q['question']}   gold: {q['gold_docs']}")
    for budget in (3, 6):
        trace = []
        answer, cost = agent(q["question"], trace, budget=budget)
        print(f"budget {budget}: {cost['model_calls']} model calls used")
        show_trace(trace)
        print(f"   final: {answer[:100]}...")
        print("   " + ("-> the cap cut off the second half's fix; the budget is a real trade-off,"
                        if budget == 3 else
                        "-> 4 calls bought the complete answer; no loop, the controller stopped by itself."))
    q = QMAP["q56"]
    print(f"unanswerable {q['id']} {q['question']!r}: the fixed pipeline honestly refuses;")
    trace = []
    answer, cost = agent(q["question"], trace)
    show_trace(trace)
    print(f"   agent final: {answer[:80]}...")
    print("-> the extra action converted an honest 'I could not find that' into a confident")
    print("   wrong answer. More actions are not always better; a real agent grades its own")
    print("   drafts for usefulness (Self-RAG's reflection) - that grader is Not run here.")

    print()
    print("=== The bill over all 64 questions ===")
    totals = {"retrievals": 0, "model_calls": 0}
    actions = {}
    improved, worse, unchanged = [], [], []
    real_fixes, proxy_only, regressions = [], [], []

    def f1(reply, answer):
        r = [w for w in tokenize(reply) if w not in GloveAverageEmbedder.STOP]
        a = [w for w in tokenize(answer) if w not in GloveAverageEmbedder.STOP]
        if not r or not a:
            return 0.0
        common = Counter(r) & Counter(a)  # multiset intersection: each word counted once per side
        same = sum(common.values())
        if same == 0:
            return 0.0
        precision, recall = same / len(r), same / len(a)
        return 2 * precision * recall / (precision + recall)

    for q in QUESTIONS:
        _, fixed_ans = fixed_pipeline(q["question"])
        trace = []
        answer, cost = agent(q["question"], trace)
        totals["retrievals"] += cost["retrievals"]
        totals["model_calls"] += cost["model_calls"]
        for action, _, _ in trace:
            actions[action] = actions.get(action, 0) + 1
        if q["gold_docs"]:
            ev = q["answer_evidence"].lower()
            f_ev, a_ev = ev[:60] in fixed_ans.lower(), ev[:60] in answer.lower()
            f_fixed, f_agent = f1(fixed_ans, q["answer"]), f1(answer, q["answer"])
            if f_agent > f_fixed + 1e-9:
                improved.append(q["id"])
                (real_fixes if a_ev and not f_ev else proxy_only).append(q["id"])
            elif f_fixed > f_agent + 1e-9:
                worse.append(q["id"])
                if f_ev and not a_ev:
                    regressions.append(q["id"])
            else:
                unchanged.append(q["id"])
    print(f"fixed pipeline: {len(QUESTIONS)} retrievals + {len(QUESTIONS)} model calls (1 + 1 every time)")
    print(f"agent         : {totals['retrievals']} retrievals + {totals['model_calls']} model calls")
    print("action counts: " + ", ".join(f"{k} x{v}" for k, v in sorted(actions.items(), key=lambda kv: -kv[1])))
    print(f"answerable questions changed by the agent, judged by word-overlap F1 with the label:")
    print(f"  improved {len(improved)} -> {', '.join(improved)}")
    print(f"     real fixes (the reply now contains the gold evidence sentence): {', '.join(real_fixes)}")
    print(f"     proxy-only (shares words with the label but STILL lacks the gold facts): {', '.join(proxy_only)}")
    print(f"  worse {len(worse)} -> {', '.join(worse)}")
    print(f"     real regressions (the gold facts the fixed reply had are gone): {', '.join(regressions)}")
    print(f"  unchanged {len(unchanged)}")
    print("the unanswerable questions: none get better (nothing can), the one honest refusal")
    print("(q56) becomes a confident wrong answer, the other 7 wrong answers stay wrong.")
    print()
    print("Summary: the agent buys its fixes with extra retrievals and extra model calls,")
    print("fixes only the failures its checks can SEE (refusals, two-part questions), and")
    print("can make things worse - even the scoring proxy gets fooled (q19, q54). A real")
    print("Self-RAG makes these decisions with a language model grading relevance and")
    print("support - that loop is Not run here.")


if __name__ == "__main__":
    main()
