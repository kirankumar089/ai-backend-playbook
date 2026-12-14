"""Judge-bias probes with human agreement, confusion counts, and seeded CIs."""
from sklearn.metrics import cohen_kappa_score, confusion_matrix
import numpy as np

def main():
 human=[1]*10+[0]*10
 judges=(("honest",human[:]),("position_biased",[1]*20),("length_biased",[1]*14+[0]*6))
 for name,judge in judges:
  agree=sum(a==b for a,b in zip(human,judge)); po=agree/20; pyes=sum(judge)/20; hyes=sum(human)/20
  pe=pyes*hyes+(1-pyes)*(1-hyes); k=(po-pe)/(1-pe) if pe<1 else 1
  rng=np.random.default_rng(0); boot=[]
  for _ in range(1000):
   ix=rng.integers(0,20,20); boot.append(np.mean([human[i]==judge[i] for i in ix]))
  lo,hi=np.percentile(boot,[2.5,97.5]); cm=confusion_matrix(human,judge,labels=[0,1]).ravel().tolist()
  print(f"{name}: agreement={agree}/20={po:.2f} kappa={cohen_kappa_score(human,judge):.2f} CI95=[{lo:.2f},{hi:.2f}] confusion={cm}")
 ordered=[1,1,1,0]; reversed_order=[0,1,0,0]; flips=sum(a!=b for a,b in zip(ordered,reversed_order))
 print(f"position swap flips={flips}/4={flips/4:.2f}; length-score correlation is not causality")
 print("All judges are programmed rules, not LLMs; labels and answers are invented.")
if __name__=="__main__": main()
