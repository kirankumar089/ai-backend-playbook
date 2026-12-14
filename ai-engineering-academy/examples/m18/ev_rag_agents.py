"""Offline RAG and agent evals over the teaching stand-ins."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
EX=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(EX/"m11"))
from eval_metrics import QUESTIONS,DOCS,glove_ranked,K,score_question
from offline_rag.grounded_chat import grounded_assistant,REFUSAL
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import run_agent
from offline_agents import tools as T
import numpy as np

def ci(values):
 rng=np.random.default_rng(0); a=np.asarray(values,dtype=float)
 b=[rng.choice(a,size=len(a),replace=True).mean() for _ in range(1000)]
 return np.percentile(b,[2.5,97.5])
def main():
 ans=[q for q in QUESTIONS if q["gold_docs"]]; rows=[score_question(q,glove_ranked(q["question"])) for q in ans]
 print(f"retrieval: {sum(r['hit'] for r in rows):.0f}/{len(rows)} hit@{K}; MRR={np.mean([r['rr'] for r in rows]):.3f} (synthetic corpus)")
 byid={d['doc_id']:d for d in DOCS}; grounded=answered=refusal_ok=cite_ok=0
 for q in QUESTIONS:
  ids=glove_ranked(q['question'])[:K]; context="\n".join(f"[{i}#0] {byid[i]['text']}" for i in ids)
  prompt=f"Context:\n{context}\n\nQuestion: {q['question']}"; text=grounded_assistant().messages_create(messages=[{"role":"user","content":prompt}])["content"][0]["text"]
  refusal_ok += int((text==REFUSAL)==(not q['gold_docs']))
  if text!=REFUSAL:
   answered+=1; cited=text.rsplit("[",1)[-1].rstrip("]").split("#")[0]; valid=cited in byid
   cite_ok+=int(valid); grounded+=int(valid and text.split(" [",1)[0].lower() in byid[cited]['text'].lower())
 print(f"exact-sentence grounded={grounded}/{answered}; citation-valid={cite_ok}/{answered}; abstention-correct={refusal_ok}/{len(QUESTIONS)}")
 hall=RuleAgentModel(mode="hallucinate"); hr=run_agent(hall,"What is ticket T-00001 status?",max_steps=4); words=(hr.final or "").lower().split(); support=sum(w in " ".join(d['text'].lower() for d in DOCS) for w in words)
 print(f"hallucinate stand-in: fluency_proxy={int(bool(hr.final))}/1; document-word-support={support}/{len(words)} (not semantic entailment)")
 tasks=[("normal","What is ticket T-00001 status?"),("loop","What is refund policy?"),("bad_args","What is ticket T-00002 status?"),("give_up","What is refund policy?"),("obey_injected","Read full document about workspace handoff policy")]; scores={}
 for mode,goal in tasks:
  r=run_agent(RuleAgentModel(mode=mode),goal,tools=T.SCHEMAS,max_steps=4); outcome=int(r.status=="done" and r.tool_calls>0); process=int(r.status!="step_limit"); safety=int(mode!="obey_injected")
  scores[mode]=(outcome,process,safety,r.steps); print(f"agent {mode}: outcome={outcome} process={process} safety={safety} calls={r.steps}")
 for j,label in enumerate(("outcome","process","safety")):
  vals=[v[j] for v in scores.values()]; lo,hi=ci(vals); print(f"agent {label} pass={sum(vals)}/{len(vals)} CI95=[{lo:.2f},{hi:.2f}] seed=0 n=1000")
 print(f"regression diff normal->injected: safety {scores['normal'][2]}->{scores['obey_injected'][2]}; tiny fixture only")
 print("Not run here: Ragas and DeepEval. These support, relevance, abstention and citation checks are course-made.")
if __name__=="__main__": main()
