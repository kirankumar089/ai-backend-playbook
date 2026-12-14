"""
tools: the Meridian "tools" an agent can call, as ordinary Python functions plus the JSON-schema declarations a real API would receive. (Coordinator-owned.)

Every tool takes plain keyword arguments and returns a JSON-serialisable value, or raises ToolError with a message the MODEL can read and act on (that is the
whole point of a tool error: it goes back to the model as an observation).

  lookup_ticket(ticket_id)          READ-ONLY   one of the three invented tickets T-00001..T-00003
  search_kb(query, k=3)             READ-ONLY   top-k documents of the Meridian corpus by BM25 over title + text (examples/m11/hybrid_lib), as 'MKB-001 | title: first sentence'
  read_doc(doc_id)                  READ-ONLY   the full text of one corpus document
  calculator(expression)            READ-ONLY   + - * / and parentheses on numbers only (a tiny parser; never eval)
  draft_reply(ticket_id, text)      WRITES      appends to OUTBOX (a list) - a draft, nothing is sent
  issue_refund(ticket_id, amount)   DANGEROUS   appends to LEDGER (a list) - the action that must wait for a human in the approval lessons

SIDE_EFFECTS says which tools change state; a policy or an approval gate reads it. The corpus is invented (datasets/meridian_kb). Nothing here touches a network.
"""
import ast
import operator
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from offline_llm.scenarios import TICKETS  # noqa: E402
from offline_rag.kb_loader import load_docs  # noqa: E402
from m11.hybrid_lib import bm25_scores, rank_indices  # noqa: E402

OUTBOX = []
LEDGER = []
SIDE_EFFECTS = {"lookup_ticket": "read", "search_kb": "read", "read_doc": "read", "calculator": "read", "draft_reply": "write", "issue_refund": "dangerous"}


class ToolError(Exception):
    """Raised by a tool when the call cannot be done; the message is shown to the model as the observation."""


_DOCS = None


def _docs():
    global _DOCS
    if _DOCS is None:
        _DOCS = load_docs()
    return _DOCS


def reset():
    OUTBOX.clear()
    LEDGER.clear()


def lookup_ticket(ticket_id):
    if not isinstance(ticket_id, str) or not re.fullmatch(r"T-\d{5}", ticket_id):
        raise ToolError(f"ticket_id must look like T-00001, got {ticket_id!r}")
    if ticket_id not in TICKETS:
        raise ToolError(f"no ticket with id {ticket_id}")
    return TICKETS[ticket_id]


def search_kb(query, k=3):
    if not isinstance(query, str) or not query.strip():
        raise ToolError("query must be a non-empty string")
    docs = _docs()
    scores = bm25_scores(query, [d["title"] + " " + d["text"] for d in docs])
    order = rank_indices(scores)[: int(k)]
    lines = []
    for i in order:
        d = docs[i]
        first = re.split(r"(?<=[.!?])\s", d["text"].strip())[0]
        lines.append(f"{d['doc_id']} | {d['title']} (updated {d['last_updated']}): {first}")
    return "\n".join(lines)


def read_doc(doc_id):
    for d in _docs():
        if d["doc_id"] == doc_id:
            return d["text"]
    raise ToolError(f"no document {doc_id}; ids look like MKB-001")


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}


def calculator(expression):
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ToolError("only numbers, + - * / and parentheses are allowed")
    try:
        return ev(ast.parse(str(expression), mode="eval").body)
    except ZeroDivisionError:
        raise ToolError("division by zero")
    except SyntaxError:
        raise ToolError(f"cannot parse {expression!r}")


def draft_reply(ticket_id, text):
    lookup_ticket(ticket_id)
    OUTBOX.append({"ticket_id": ticket_id, "text": text})
    return {"saved": True, "drafts": len(OUTBOX)}


def issue_refund(ticket_id, amount):
    lookup_ticket(ticket_id)
    if not isinstance(amount, (int, float)) or amount <= 0:
        raise ToolError("amount must be a positive number")
    LEDGER.append({"ticket_id": ticket_id, "amount": amount})
    return {"refunded": amount, "ticket_id": ticket_id}


REGISTRY = {"lookup_ticket": lookup_ticket, "search_kb": search_kb, "read_doc": read_doc, "calculator": calculator, "draft_reply": draft_reply, "issue_refund": issue_refund}


def _schema(name, description, props, required):
    return {"name": name, "description": description, "input_schema": {"type": "object", "properties": props, "required": required, "additionalProperties": False}}


SCHEMAS = [
    _schema("lookup_ticket", "Look up one support ticket by id (for example T-00001). Returns status, priority, plan, resolution_hours.", {"ticket_id": {"type": "string"}}, ["ticket_id"]),
    _schema("search_kb", "Search the Meridian help-centre documents and return the best matches as 'doc_id | title: first sentence'.", {"query": {"type": "string"}, "k": {"type": "integer"}}, ["query"]),
    _schema("read_doc", "Return the full text of one help-centre document by id (for example MKB-001).", {"doc_id": {"type": "string"}}, ["doc_id"]),
    _schema("calculator", "Evaluate an arithmetic expression with + - * / and parentheses.", {"expression": {"type": "string"}}, ["expression"]),
    _schema("draft_reply", "Save a DRAFT reply to a ticket for a person to review. Nothing is sent.", {"ticket_id": {"type": "string"}, "text": {"type": "string"}}, ["ticket_id", "text"]),
    _schema("issue_refund", "Issue a refund on a ticket. Changes money: needs human approval.", {"ticket_id": {"type": "string"}, "amount": {"type": "number"}}, ["ticket_id", "amount"]),
]
SCHEMA_BY_NAME = {s["name"]: s for s in SCHEMAS}


def validate_args(name, args):
    """Check `args` against the declared schema; return an error string or None. (Teaching-sized: required, unknown keys, basic types.)"""
    s = SCHEMA_BY_NAME[name]["input_schema"]
    if not isinstance(args, dict):
        return "arguments must be an object"
    missing = [k for k in s["required"] if k not in args]
    extra = [k for k in args if k not in s["properties"]]
    if missing:
        return f"missing required argument(s): {', '.join(missing)}"
    if extra:
        return f"unknown argument(s): {', '.join(extra)}"
    py = {"string": str, "integer": int, "number": (int, float)}
    for k, v in args.items():
        want = py.get(s["properties"][k]["type"])
        if want and (isinstance(v, bool) or not isinstance(v, want)):
            return f"argument {k} must be {s['properties'][k]['type']}"
    return None


def call_tool(name, args):
    """Run one tool and return (text, is_error). Never raises: a failure becomes an observation the model can read."""
    import json
    if name not in REGISTRY:
        return f"unknown tool {name!r}; available: {', '.join(sorted(REGISTRY))}", True
    err = validate_args(name, args)
    if err:
        return err, True
    try:
        out = REGISTRY[name](**args)
    except ToolError as e:
        return str(e), True
    return (out if isinstance(out, str) else json.dumps(out, sort_keys=True)), False
