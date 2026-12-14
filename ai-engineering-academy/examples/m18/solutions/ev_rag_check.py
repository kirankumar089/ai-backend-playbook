from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "m11"))
from eval_metrics import QUESTIONS, DOCS, glove_ranked, score_question, K
from offline_rag.grounded_chat import grounded_assistant, REFUSAL
import numpy as np
ans=[q for q in QUESTIONS if q["gold_docs"]]
rows=[score_question(q,glove_ranked(q["question"])) for q in ans]
print(f"retrieval hit@{K}={sum(r['hit'] for r in rows):.0f}/{len(rows)} MRR={np.mean([r['rr'] for r in rows]):.3f}")
print(f"unanswerable={sum(not q['gold_docs'] for q in QUESTIONS)}")
