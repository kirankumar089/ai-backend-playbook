import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score, f1_score, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.dummy import DummyClassifier
# Hand table: TP=2, FP=1, FN=1, TN=4.
y = np.array([1,1,1,0,0,0,0,0]); pred = np.array([1,1,0,1,0,0,0,0])
print("matrix [[TN,FP],[FN,TP]]", confusion_matrix(y,pred).tolist())
print("accuracy", round(accuracy_score(y,pred),3), "precision", round(precision_score(y,pred),3), "recall", round(recall_score(y,pred),3), "f1", round(f1_score(y,pred),3))
# 1 positive in 100: always-negative accuracy paradox.
yrare=np.array([1]+[0]*99); no=np.zeros(100,dtype=int); print("rare positives", int(yrare.sum()), "always-no accuracy", accuracy_score(yrare,no), "recall", recall_score(yrare,no))
# Eight scored cases, sorted labels are not assumed; AUC counts positive-negative pairs.
scores=np.array([.9,.8,.4,.3,.7,.6,.2,.1]); labels=np.array([1,1,1,1,0,0,0,0])
print("threshold 0.5", confusion_matrix(labels,scores>=.5).tolist(), "AUC", roc_auc_score(labels,scores))
fpr,tpr,thresholds=roc_curve(labels,scores); print("ROC points", [(round(float(a),2),round(float(b),2)) for a,b in zip(fpr,tpr)])
print("AUC hand: positive wins 4+4+2+2=12 of 16 pairs = 0.75")
print("threshold sweep", [(round(float(t),1), round(float(recall_score(labels,scores>=t)),2), round(float(precision_score(labels,scores>=t)),2)) for t in [.8,.5,.3]])
from sklearn.metrics import precision_recall_curve
pr, rc, _ = precision_recall_curve(labels,scores); print("PR endpoints", (round(float(rc[0]),2),round(float(pr[0]),2)), (round(float(rc[-1]),2),round(float(pr[-1]),2)))
# Stratified folds preserve class proportions; scores estimate variation across partitions.
x=np.arange(40).reshape(-1,1); yy=np.array([0,1]*20); cv=StratifiedKFold(n_splits=4,shuffle=True,random_state=8)
print("stratified fold sizes", [len(te) for _,te in cv.split(x,yy)])
print("dummy CV accuracy", [round(float(v),3) for v in cross_val_score(DummyClassifier(strategy='most_frequent'),x,yy,cv=cv)])
# Standard error for an accuracy estimate, using the plug-in binomial formula.
p,n=0.75,8; print("accuracy SE sqrt(.75*.25/8)", round((p*(1-p)/n)**.5,3))
