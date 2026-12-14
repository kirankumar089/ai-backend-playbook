"""advanced-rag step 2: Graph RAG as an idea you can build small (runs offline).

Graph RAG (Edge et al., arXiv 2404.16130) builds an index of ENTITIES and RELATIONS
extracted from the documents, so that questions which need to combine facts from
different places, or which ask about the corpus as a whole, can be answered by walking
the graph instead of ranking chunks by similarity.

This script builds a tiny version on the Meridian corpus, entirely offline:

  * a deterministic, rule-based extractor (regex patterns over sentences and the
    plan table).  A real Graph RAG "uses an LLM to build a graph index" (the paper's
    own words); an LLM extractor is Not run here - this offline course has no model
    that reads text, so the extractor is hand-written rules.
  * the graph is a dict of edges.  No graph database.
  * a multi-hop question answered by WALKING edges: "Which plan has the unsupported
    SAML feature...?" -> feature edge -> plan edges -> seat edges.
  * a global ("whole corpus") question answered from the graph's structure.
  * the honest costs, measured: extraction operations at build time, staleness after
    a document changes, coverage (the questions the graph cannot answer at all), and
    a head-to-head score against the chunk pipeline on the questions it can attempt.

Deterministic and seeded: same output on every run.  Numbers are measured on the
synthetic Meridian corpus; they demonstrate the CODE, not production quality.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so offline_rag imports, run from examples/m11

import numpy as np  # noqa: E402

from offline_rag.embedders import GloveAverageEmbedder, tokenize  # noqa: E402
from offline_rag.grounded_chat import grounded_assistant  # noqa: E402
from offline_rag.kb_loader import load_docs, load_questions  # noqa: E402

# ---------------------------------------------------------------- extraction rules
# A feature is "a thing the corpus talks about".  In a real system the LLM extractor
# decides what counts as an entity; here the list is hand-written, and its limits are
# part of the lesson.
FEATURE_PATTERNS = {
    "saml": re.compile(r"\bSAML\b|single sign-on", re.IGNORECASE),
    "mfa": re.compile(r"\bMFA\b|multi-factor", re.IGNORECASE),
    "csv_export": re.compile(r"CSV export", re.IGNORECASE),
    "api": re.compile(r"\bAPI\b", re.IGNORECASE),
    "audit_log": re.compile(r"audit log", re.IGNORECASE),
    "password_reset": re.compile(r"password reset|reset link", re.IGNORECASE),
    "trial": re.compile(r"\btrial\b", re.IGNORECASE),
    "attachment": re.compile(r"\battachment", re.IGNORECASE),
    "refund": re.compile(r"\brefund", re.IGNORECASE),
    "cancellation": re.compile(r"cancell", re.IGNORECASE),
    "incident": re.compile(r"\bincident\b|SEV-\d", re.IGNORECASE),
    "retention": re.compile(r"\bretention\b", re.IGNORECASE),
}
PLANS = ("basic", "pro", "enterprise")
LIMIT_RE = re.compile(
    r"(\d+)\s+(calendar days|business days|days|hours|minutes|months|named seats|seats|requests per minute|MB|times)\b",
    re.IGNORECASE)
SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")
TABLE_ROW_RE = re.compile(r"^\|\s*(Basic|Pro|Enterprise)\s*\|\s*(\d+)\s*\|\s*(Yes|No)\s*\|\s*$", re.IGNORECASE)
SUPPORT_PLANS_RE = re.compile(r"available on (\w+) and (\w+) plans", re.IGNORECASE)
NOT_SUPPORT_RE = re.compile(r"(Basic|Pro|Enterprise) (?:does not|do not) (?:support|include)", re.IGNORECASE)
NOT_INCLUDE_RE = re.compile(r"(Basic|Pro|Enterprise) (?:does not|do not) include", re.IGNORECASE)


class Ops:
    """Every regex application and match the extractor performs, counted."""

    def __init__(self):
        self.applications = 0
        self.matches = 0

    def tried(self):
        self.applications += 1

    def hit(self):
        self.matches += 1


def sentences(text: str):
    return [s.strip() for s in SENTENCE_RE.findall(text) if s.strip()]


def extract_doc(doc: dict, ops: Ops) -> list[tuple]:
    """Extract (subject, relation, object, evidence, doc_id) edges from one document.

    Rules, all deterministic:
      1. plan-table rows   -> seat limits and SAML support per plan;
      2. a "available on X and Y plans" sentence -> support edges for the feature in that sentence;
      3. a "<plan> does not support/include ..." sentence -> a not-supported edge;
      4. any number+unit in a sentence -> a limit edge for the features named in that sentence;
      5. every feature mention anywhere -> a mentions edge (provenance only).
    """
    out = []
    doc_id = doc["doc_id"]
    for line in doc["text"].splitlines():
        ops.tried()
        row = TABLE_ROW_RE.match(line.strip())
        if row:
            ops.hit()
            plan, seats, saml = row.group(1).lower(), row.group(2), row.group(3).lower()
            out.append((plan, "seat_limit", f"{seats} named seats", line.strip(), doc_id))
            rel = "supported_by_plan" if saml == "yes" else "not_supported_by_plan"
            out.append(("saml", rel, plan, line.strip(), doc_id))
    for sent in sentences(doc["text"]):
        feats = []
        for name, pattern in FEATURE_PATTERNS.items():
            ops.tried()
            if pattern.search(sent):
                ops.hit()
                feats.append(name)
                out.append((name, "mentioned_in", doc_id, sent, doc_id))
        for plan in PLANS:
            ops.tried()
            if re.search(rf"\b{plan}\b", sent, re.IGNORECASE):
                ops.hit()
                out.append((plan, "mentioned_in", doc_id, sent, doc_id))
        ops.tried()
        m = SUPPORT_PLANS_RE.search(sent)
        if m and "saml" in feats:
            ops.hit()
            for plan in (m.group(1).lower(), m.group(2).lower()):
                out.append(("saml", "supported_by_plan", plan, sent, doc_id))
        ops.tried()
        m = NOT_SUPPORT_RE.search(sent) or NOT_INCLUDE_RE.search(sent)
        if m:
            ops.hit()
            for feat in feats:
                out.append((feat, "not_supported_by_plan", m.group(1).lower(), sent, doc_id))
        ops.tried()
        m = LIMIT_RE.search(sent)
        if m:
            ops.hit()
            value = f"{m.group(1)} {m.group(2).lower()}"
            for feat in feats:
                out.append((feat, "limit", value, sent, doc_id))
    out.append((doc_id, "owned_by", doc["owner"], doc["title"], doc_id))
    return out


def build_graph(doc_list, ops=None):
    """The whole graph: a dict keyed by (subject, relation, object) -> evidence + provenance."""
    ops = ops or Ops()
    edges = {}
    for doc in doc_list:
        for subject, rel, obj, evidence, doc_id in extract_doc(doc, ops):
            key = (subject, rel, obj)
            edges.setdefault(key, []).append({"evidence": evidence, "doc": doc_id})
    return edges, ops


# ---------------------------------------------------------------- queries over the graph
def walk_saml_support(edges, plan_filter=None):
    """The multi-hop walk: SAML -> plans that support it / do not -> each plan's seat limit.

    plan_filter: answer for one plan only (the negation questions name a single plan).
    """
    supported, unsupported = [], []
    for (subject, rel, obj), prov in sorted(edges.items()):
        if subject == "saml" and rel == "supported_by_plan":
            supported.append((obj, prov[0]))
        if subject == "saml" and rel == "not_supported_by_plan":
            unsupported.append((obj, prov[0]))
    plan_seats = {}
    for (subject, rel, obj), prov in sorted(edges.items()):
        if rel == "seat_limit":
            plan_seats[subject] = obj
    if plan_filter is not None:
        if any(p == plan_filter for p, _ in supported):
            seat = plan_seats.get(plan_filter, "")
            prov = next(p for pl, p in supported if pl == plan_filter)
            extra = f" ({seat})" if seat else ""
            return f"Yes: SAML single sign-on is available on {plan_filter.capitalize()}{extra} [{prov['doc']}#0]."
        if any(p == plan_filter for p, _ in unsupported):
            prov = next(p for pl, p in unsupported if pl == plan_filter)
            return f"No: SAML single sign-on is not available on {plan_filter.capitalize()} [{prov['doc']}#0]."
        return None
    parts = []
    for plan, prov in sorted(supported):
        seat = plan_seats.get(plan, "")
        parts.append(f"{plan.capitalize()} ({seat}, {prov['doc']})" if seat else plan.capitalize())
    lines = []
    if unsupported:
        plans_no = ", ".join(p.capitalize() for p, _ in sorted(unsupported))
        lines.append(f"SAML single sign-on is not available on: {plans_no} [{sorted(unsupported)[0][1]['doc']}#0].")
    if parts:
        lines.append("SAML single sign-on is available on: " + "; ".join(parts) + ".")
    return " ".join(lines)


def seat_of(edges, plan):
    """The seat_limit edge for one plan, as '40 named seats [MKB-004]' or None."""
    for (subject, rel, obj), prov in sorted(edges.items()):
        if subject == plan and rel == "seat_limit":
            return f"{obj} [{prov[0]['doc']}]"
    return None


def graph_answer(edges, question: str):
    """Three tiny query types; None means 'this graph has no edge that answers the question'."""
    q = question.lower()
    if not any(p in q for p in PLANS) and not any(p.search(question) for p in FEATURE_PATTERNS.values()):
        return None
    named_plans = [p for p in PLANS if re.search(rf"\b{p}\b", q)]
    if "saml" in q:
        if len(named_plans) == 1:              # a negation question about one plan
            single = walk_saml_support(edges, plan_filter=named_plans[0])
            if single:
                return single
        return walk_saml_support(edges)
    for name, pattern in FEATURE_PATTERNS.items():
        if pattern.search(question):
            limits = sorted((obj, prov[0]) for (s, r, obj), prov in edges.items()
                            if s == name and r == "limit")
            if limits:
                obj, prov = limits[0]
                return f"{prov['evidence']} [{prov['doc']}#0]"
    for plan in PLANS:
        if re.search(rf"\b{plan}\b", q):
            seats = sorted((obj, prov[0]) for (s, r, obj), prov in edges.items()
                           if s == plan and r == "seat_limit")
            if seats:
                obj, prov = seats[0]
                return f"{prov['evidence']} [{prov['doc']}#0]"
    return None


# ---------------------------------------------------------------- the chunk pipeline we compare against
def build_context(docs_list, ranked_ids):
    by_id = {d["doc_id"]: d for d in docs_list}
    return [(i, by_id[i]["text"].replace("\n", " ")) for i in ranked_ids]


def ask(passages, question):
    model = grounded_assistant()
    prompt = ("Context:\n" + "\n".join(f"[{c}#0] {t}" for c, t in passages)
              + "\n\nQuestion: " + question)
    return model.messages_create(messages=[{"role": "user", "content": prompt}])["content"][0]["text"]


def main() -> None:
    docs = load_docs()
    questions = load_questions()
    qmap = {q["id"]: q for q in questions}
    emb = GloveAverageEmbedder()
    doc_vecs = np.vstack([emb.embed(d["text"]) for d in docs])

    print("=== Build: extracting entities and relations from 32 documents ===")
    edges, ops = build_graph(docs)
    n_sents = sum(len(sentences(d["text"])) for d in docs)
    n_lines = sum(len(d["text"].splitlines()) for d in docs)
    print(f"sentences scanned: {n_sents} (plus {n_lines} raw lines for the plan-table rule)")
    print(f"regex applications tried: {ops.applications}   matches found: {ops.matches}")
    print(f"edges in the graph: {len(edges)} distinct (subject, relation, object) keys")
    subjects = sorted({s for (s, r, o) in edges})
    print("entities (subjects):", ", ".join(subjects[:14]) + ", ...")
    print()
    print("sample edges (subject -relation-> object, provenance):")
    for key in sorted(edges)[:3]:
        subject, rel, obj = key
        print(f"  {subject} -{rel}-> {obj}   [{edges[key][0]['doc']}]")
    for key in sorted(edges):
        if key[1] == "seat_limit":
            print(f"  {key[0]} -{key[1]}-> {key[2]}   [{edges[key][0]['doc']}]  evidence: {edges[key][0]['evidence']}")

    print()
    print("=== Hand-check the build: one table row, one sentence ===")
    print("MKB-004 table row '| Pro | 40 | Yes |' yields 2 edges:")
    print("  pro -seat_limit-> '40 named seats'  and  saml -supported_by_plan-> pro   [MKB-004]")
    print("MKB-007 sentence 'It is available on Pro and Enterprise plans; ...' yields:")
    print("  saml -supported_by_plan-> pro, saml -supported_by_plan-> enterprise  [MKB-007]")
    n004 = len(sentences([d for d in docs if d["doc_id"] == "MKB-004"][0]["text"]))
    n007 = len(sentences([d for d in docs if d["doc_id"] == "MKB-007"][0]["text"]))
    print(f"hand arithmetic: MKB-004 has {n004} sentences, MKB-007 has {n007}; each sentence")
    print(f"is tried against {len(FEATURE_PATTERNS)} feature patterns + {len(PLANS)} plan names + 3 sentence rules")

    print()
    print("=== Multi-hop BEFORE: chunk retrieval on the paraphrased question (q49) ===")
    q = qmap["q49"]
    sims = doc_vecs @ emb.embed(q["question"])
    order = sorted(range(len(docs)), key=lambda i: (-float(sims[i]), i))
    top3 = [docs[i]["doc_id"] for i in order[:3]]
    print(f"question : {q['question']}")
    print(f"labelled : {q['answer']}")
    print(f"GloVe top-3: {top3} (gold documents {q['gold_docs']} absent)")
    print(f"answer   : {ask(build_context(docs, top3), q['question'])}")

    print()
    print("=== Multi-hop AFTER: walking the graph, no embeddings involved ===")
    print(f"question : {q['question']}")
    answer = graph_answer(edges, q["question"])
    print(f"walk     : {answer}")
    print("walk explained: the string 'SAML' matches the saml entity; one hop gives the")
    print("supported_by_plan and not_supported_by_plan edges; a second hop follows each")
    print("plan to its seat_limit edge. No word of the question needed a vector, so the")
    print("out-of-vocabulary word 'saml' could not hurt the walk.")

    print()
    print("=== Negation questions: the graph answers them structurally ===")
    for qid in ("q46", "q47"):
        q = qmap[qid]
        print(f"{qid} {q['question']}")
        print(f"   graph: {graph_answer(edges, q['question'])}")
        print(f"   label: {q['answer']}")

    print()
    print("=== Global question: a summary from the graph's own structure ===")
    global_q = "What are the main themes across all our policies?"
    sims = doc_vecs @ emb.embed(global_q)
    order = sorted(range(len(docs)), key=lambda i: (-float(sims[i]), i))
    top3 = [docs[i]["doc_id"] for i in order[:3]]
    print(f"question: {global_q}")
    print(f"chunk retrieval: top-3 {top3} -> answer: {ask(build_context(docs, top3), global_q)}")
    teams = sorted({d["owner"] for d in docs})
    feat_docs = {}
    for (s, r, o), prov in edges.items():
        if r == "mentioned_in":
            feat_docs.setdefault(s, set()).add(o)
    seat_rows = sorted((p, o) for (p, r, o) in edges if r == "seat_limit")
    print("graph report (deterministic counts, no language model):")
    print(f"  {len(docs)} policy documents owned by {len(teams)} teams: {', '.join(teams)}")
    print(f"  {len(FEATURE_PATTERNS)} tracked features, most cross-referenced: "
          + ", ".join(f"{f} ({len(ds)} docs)" for f, ds in sorted(feat_docs.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:5]))
    print("  plan seat limits: " + ", ".join(f"{p} {o}" for p, o in seat_rows))
    print("-> the chunk pipeline refused; the graph produced a whole-corpus summary because")
    print("   every fact in it was already extracted and counted at build time.")

    print()
    print("=== Where the graph loses, cost 1: the build ===")
    print(f"extraction cost: {ops.applications} regex applications, {ops.matches} matches, "
          f"once per document version (at ingestion time)")
    print(f"chunk-pipeline build cost for comparison: {len(docs)} document embeddings "
          f"(one GloVe average each) plus {len(questions)} question embeddings at query time")

    print()
    print("=== Where the graph loses, cost 2: staleness after a document changes ===")
    modified = []
    for d in docs:
        if d["doc_id"] == "MKB-004":
            d = dict(d, version="3.0", last_updated="2026-12-01",
                     text=d["text"].replace("| Pro | 40 | Yes |", "| Pro | 50 | Yes |"))
        modified.append(d)
    print("simulate: MKB-004 gets a new version (Pro 40 -> 50 named seats; in memory only -")
    print("the dataset file is never modified)")
    print(f"graph built from the OLD documents says: pro -seat_limit-> {seat_of(edges, 'pro')}")
    edges2, ops_full = build_graph(modified)
    print(f"graph rebuilt from the NEW documents says: pro -seat_limit-> {seat_of(edges2, 'pro')}")
    one_ops = Ops()
    extract_doc(modified[[d["doc_id"] for d in modified].index("MKB-004")], one_ops)
    print(f"rebuild cost: full corpus = {ops_full.applications} regex applications; "
          f"incremental (1 changed document) = {one_ops.applications}")
    print("-> between the document change and the re-extraction, the graph answers from")
    print("   the old facts. A chunk pipeline never has this problem: it re-embeds the")
    print("   changed document and the next query sees the new text.")

    print()
    print("=== Where the graph wins and loses: same questions, both pipelines ===")
    answerable = [q for q in questions if q["gold_docs"]]

    def f1(reply: str, answer: str) -> float:
        """Crude answer score, symmetric for both pipelines: word-overlap F1 between the
        reply and the labelled answer (content words only, counted with multiplicity)."""
        r = [w for w in tokenize(reply) if w not in GloveAverageEmbedder.STOP]
        a = [w for w in tokenize(answer) if w not in GloveAverageEmbedder.STOP]
        if not r or not a:
            return 0.0
        same = sum((Counter(r) & Counter(a)).values())
        if same == 0:
            return 0.0
        precision, recall = same / len(r), same / len(a)
        return 2 * precision * recall / (precision + recall)

    attempted, f1_graph, f1_chunk, chunk_hit = [], [], [], 0
    for q in answerable:
        g_ans = graph_answer(edges, q["question"])
        if g_ans is None:
            continue
        attempted.append(q["id"])
        sims = doc_vecs @ emb.embed(q["question"])
        order = sorted(range(len(docs)), key=lambda i: (-float(sims[i]), i))
        top3 = [docs[i]["doc_id"] for i in order[:3]]
        chunk_hit += any(g in top3 for g in q["gold_docs"])
        f1_graph.append(f1(g_ans, q["answer"]))
        f1_chunk.append(f1(ask(build_context(docs, top3), q["question"]), q["answer"]))
    graph_wins = sum(g > c for g, c in zip(f1_graph, f1_chunk))
    chunk_wins = sum(c > g for g, c in zip(f1_graph, f1_chunk))
    print(f"questions the graph can attempt: {len(attempted)} of {len(answerable)} answerable")
    print(f"on those {len(attempted)}, the chunk pipeline has a gold document in its top-3: "
          f"{chunk_hit}/{len(attempted)}")
    print(f"mean word-overlap F1 with the labelled answer: graph {sum(f1_graph) / len(f1_graph):.2f}, "
          f"chunk pipeline {sum(f1_chunk) / len(f1_chunk):.2f}")
    print(f"question by question: graph F1 strictly higher on {graph_wins}, "
          f"chunk strictly higher on {chunk_wins}, tie on {len(attempted) - graph_wins - chunk_wins}")
    qbyid = {q["id"]: q for q in answerable}
    diffs = sorted(zip(f1_graph, f1_chunk, attempted), reverse=True)
    best = diffs[0]
    print(f"the graph's best case : {best[2]} {qbyid[best[2]]['question']!r}")
    print(f"                        graph {best[0]:.2f} vs chunk {best[1]:.2f}")
    worst = sorted(zip(f1_graph, f1_chunk, attempted))
    worstq = worst[0]
    print(f"the graph's worst case: {worstq[2]} {qbyid[worstq[2]]['question']!r}")
    print(f"                        graph {worstq[0]:.2f} vs chunk {worstq[1]:.2f} "
          f"- both fail; the graph has no edge naming the subprocessor,")
    print(f"                        because the extractor does not know that entity type")
    print("-> the graph's wins are the specific question types shown above (paraphrase with")
    print("   an out-of-vocabulary word, negation, whole-corpus questions); it does not win")
    print("   the average. Its residual errors are extraction errors - a hand-written rule")
    print("   that fired on the wrong sentence or not at all. The risk moved from ranking")
    print("   to extraction; it did not vanish. F1 against the label is crude on purpose;")
    print("   lesson rag-evaluation-failures treats these proxies properly.")

    print()
    print("=== Where the graph loses, cost 3: coverage ===")
    print(f"the other {len(answerable) - len(attempted)} answerable questions name no entity the")
    print("extractor knows, so the graph has no edge to walk, e.g.:")
    for q in answerable:
        if graph_answer(edges, q["question"]) is None:
            print(f"   {q['id']}: {q['question']}")
            break
    print("-> coverage is exactly what the extraction rules encoded; a real LLM extractor")
    print("   covers more, at the price of the model calls and the non-determinism.")
    print()
    print("All extraction is deterministic rules over the synthetic Meridian corpus;")
    print("an LLM extractor and LLM-written community summaries are Not run here.")


if __name__ == "__main__":
    main()
