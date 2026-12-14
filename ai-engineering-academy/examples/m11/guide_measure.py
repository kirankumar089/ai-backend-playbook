"""Milestone 5 check: score the labelled questions per category and reproduce the lesson's table."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from eval_metrics import ANSWERABLE, DOC_VECS, EMB, DOCS, glove_ranked, keyword_ranked, score_question
from offline_rag.kb_loader import load_questions

def per_category(ranker):
    hits = {}
    for q in ANSWERABLE:
        s = score_question(q, ranker(q["question"]))
        c = q["category"]
        h, n = hits.get(c, (0, 0))
        hits[c] = (h + int(s["hit"]), n + 1)
    return hits
glove, keyword = per_category(glove_ranked), per_category(keyword_ranked)
assert sum(v[0] for v in glove.values()) == 46 and sum(v[0] for v in keyword.values()) == 46
assert glove["paraphrase"] == (10, 14) and keyword["paraphrase"] == (5, 14)
print(f"glove hit@3 {sum(v[0] for v in glove.values())}/56, keyword {sum(v[0] for v in keyword.values())}/56 - same total, different profiles")
for c in sorted(glove):
    print(f"  {c:<12} glove {glove[c][0]}/{glove[c][1]}  keyword {keyword[c][0]}/{keyword[c][1]}")
# The answer stage is a separate surface: retrieval hit 46/56 but only 21/56 replies carry the evidence.
qs = load_questions()
assert len(qs) == 64 and len([q for q in qs if not q["gold_docs"]]) == 8
print("64 labelled questions: 56 answerable + 8 unanswerable; the 8 need refusal scoring, not hit@3 (lesson eval_generation_metrics: reply-correct 21/56)")
