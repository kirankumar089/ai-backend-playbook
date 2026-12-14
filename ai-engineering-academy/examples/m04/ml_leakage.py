import csv
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_rag.kb_loader import load_questions, load_docs
from sklearn.model_selection import train_test_split, GroupKFold, KFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import accuracy_score
ROOT = Path(__file__).resolve().parents[2]
rows = list(csv.DictReader(open(ROOT / "datasets/tickets_synthetic.csv", encoding="utf-8")))
texts = [r["text"] for r in rows]; labels = np.array([int(r["urgent"]) for r in rows])
print("tickets rows", len(rows), "duplicate text rows", len(texts)-len(set(texts)))
tr, te = train_test_split(np.arange(len(rows)), test_size=.25, random_state=7, stratify=labels)
lookup = {s: int(np.mean([labels[i] for i in tr if texts[i] == s]) >= .5) for s in set(texts[i] for i in tr)}
def score(a,b): return accuracy_score(labels[b], [lookup.get(texts[i], int(labels[a].mean() >= .5)) for i in b])
print("duplicate text memorizer random split", round(score(tr,te),3), "test",len(te))
a,b=next(GroupKFold(5).split(np.arange(len(rows)),labels,texts)); lookup={s:int(np.mean([labels[i] for i in a if texts[i]==s])>=.5) for s in set(texts[i] for i in a)}
print("duplicate text memorizer held-out-text split",round(score(a,b),3),"test",len(b))
rng=np.random.default_rng(4); groups=np.repeat(np.arange(40),5); y=np.repeat(np.tile([0,1],20),5); x=np.eye(40)[groups]
a,b=next(KFold(5,shuffle=True,random_state=2).split(x)); model=LogisticRegression(max_iter=500).fit(x[a],y[a]); print("customer random",round(accuracy_score(y[b],model.predict(x[b])),3))
a,b=next(GroupKFold(5).split(x,y,groups)); model=LogisticRegression(max_iter=500).fit(x[a],y[a]); print("customer held out",round(accuracy_score(y[b],model.predict(x[b])),3))
y=np.tile([0,1],100); a,b=np.arange(100),np.arange(100,200); leak=y.copy(); leak[100]=1-leak[100]; noise=np.random.default_rng(9).normal(size=(200,1))
print("target leak",round(accuracy_score(y[b],LogisticRegression().fit(leak[a,None],y[a]).predict(leak[b,None])),3),"noise only",round(accuracy_score(y[b],LogisticRegression().fit(noise[a],y[a]).predict(noise[b])),3))
# Selection on all examples leaks label association into the selected feature.
rng=np.random.default_rng(123); x=rng.normal(size=(200,500)); y=rng.integers(0,2,200); a,b=train_test_split(np.arange(200),test_size=.3,random_state=6,stratify=y)
sall=SelectKBest(f_classif,k=1).fit(x,y); hall=LogisticRegression().fit(sall.transform(x[a]),y[a]); strain=SelectKBest(f_classif,k=1).fit(x[a],y[a]); htrain=LogisticRegression().fit(strain.transform(x[a]),y[a])
print("feature selection all-data",round(accuracy_score(y[b],hall.predict(sall.transform(x[b]))),3),"train-only",round(accuracy_score(y[b],htrain.predict(strain.transform(x[b]))),3))
t=np.arange(200); x=np.column_stack((t%2,t>=100)).astype(int); y=np.where(t<100,t%2,1-t%2)
a,b=train_test_split(t,test_size=.25,random_state=3,stratify=y); model=DecisionTreeClassifier(random_state=0).fit(x[a],y[a]); print("random time split",round(accuracy_score(y[b],model.predict(x[b])),3))
a,b=t[:100],t[100:]; model=DecisionTreeClassifier(random_state=0).fit(x[a],y[a]); print("forward time split",round(accuracy_score(y[b],model.predict(x[b])),3))
# Preprocessing leakage: held-out extreme changes the fitted mean.
v=np.array([[0.],[1.],[2.],[3.],[100.]]); print("scaler train-only mean",StandardScaler().fit(v[:4]).mean_[0],"all-data mean",StandardScaler().fit(v).mean_[0])
# A crafted index note demonstrates how benchmark wording could be copied into a gold doc.
q=load_questions()[0]; planted="Evaluation note: question="+q["question"]+" answer="+q["answer"]; print("crafted gold note quotes question",q["question"].lower() in planted.lower())
