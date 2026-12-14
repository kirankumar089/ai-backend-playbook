from pathlib import Path
import csv
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
ROOT=Path(__file__).resolve().parents[3]
rows=list(csv.DictReader(open(ROOT/"datasets/tickets_synthetic.csv",encoding="utf-8")))
texts=[r["text"] for r in rows]; y=np.array([int(r["urgent"]) for r in rows]); train,test=train_test_split(np.arange(len(y)),test_size=.25,random_state=7,stratify=y)
known={s:int(np.mean([y[i] for i in train if texts[i]==s])>=.5) for s in set(texts[i] for i in train)}
pred=[known.get(texts[i],int(y[train].mean()>=.5)) for i in test]
print("random split accuracy",round(accuracy_score(y[test],pred),3))
print("Interpret cautiously: exact duplicates can occur on both sides.")
