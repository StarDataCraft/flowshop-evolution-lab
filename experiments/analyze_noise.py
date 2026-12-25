import json,numpy as np
from scipy import stats
Q=json.load(open("results/noise.json")); A={}
for q in Q: A.setdefault(q["arm"],{})[q["seed"]]=q
rng=np.random.default_rng(0); out={"arms":{},"tests":[]}
for a,d in A.items():
    v=np.array([q["val"] for q in d.values()]); b=rng.choice(v,(10000,len(v))).mean(1); out["arms"][a]=dict(n=len(v),search_fit=float(np.mean([q["search_fit"] for q in d.values()])),val=float(v.mean()),val_ci=[float(x) for x in np.quantile(b,[.025,.975])],val_values=v.tolist(),candidates=float(np.mean([q["candidates"] for q in d.values()]))); print(a,out["arms"][a])
P=[("random-fixed","ga-fixed"),("random-fresh","evolve-fresh"),("random-fixed","random-fresh"),("ga-fixed","evolve-fresh"),("random-fixed","evolve-fresh")]
for a,b in P:
    x,y=[np.array([q["val"] for q in A[k].values()]) for k in(a,b)]; u=stats.mannwhitneyu(x,y); out["tests"].append(dict(a=a,b=b,diff=float(x.mean()-y.mean()),p=float(u.pvalue),A12=float(u.statistic/len(x)/len(y))))
m=0
for k,t in enumerate(sorted(out["tests"],key=lambda t:t["p"])): m=max(m,min(1,t["p"]*(len(P)-k))); t["p_holm"]=m
for t in out["tests"]: print(t)
json.dump(out,open("results/noise_summary.json","w"),indent=1)
