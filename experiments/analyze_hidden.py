import json,numpy as np
from scipy import stats
from ael.instances import taillard_set
H=json.load(open("results/hidden_raw.json")); ref=dict(H["ref"]); ref.update({x["name"]:x["ref"] for x in taillard_set()})
D={};G={};bad={}
for a,x,g,s,t,f,ck,ce in H["rows"]:
    G[x]=g
    if t is None: bad[a]=bad.get(a,0)+1; continue
    D.setdefault(a,{}).setdefault(x,[]).append(t)
for x in ref: ref[x]=min([ref[x]]+[min(D[a][x]) for a in D]) if not x.startswith("ta") else ref[x]
X=sorted(G); R={a:np.array([100*(np.mean(D[a][x])/ref[x]-1) for x in X]) for a in D}; g=np.array([G[x] for x in X]); sup=np.array(["taillard" if q.startswith("tai") else "shift" if q.startswith("shift") else q for q in g])
rng=np.random.default_rng(0)
def ci(d): b=d[rng.integers(0,len(d),(10000,len(d)))].mean(1); return [float(v) for v in np.quantile(b,[.025,.975])]
out=dict(arpd={a:{q:float(R[a][sup==q].mean()) for q in("iid","smaller","larger","shift","taillard")}|{"all":float(R[a].mean())} for a in R},arpd_fine={a:{q:float(R[a][g==q].mean()) for q in sorted(set(g))} for a in R},counts={q:int((sup==q).sum()) for q in set(sup)},failures=bad,tests=[],salt=H["salt"],drawn_at=H["drawn_at"])
for a in R: print(f"{a:20s}"," ".join(f"{k}={v:.3f}" for k,v in out["arpd"][a].items()))
for a in("evolved","evolved-simplified"):
    for b in("tuned IG","IG_ALL (2017)","IG_ALL +tie","IG_RS (2007)"):
        for q in("all","iid","smaller","larger","shift","taillard"):
            m=np.ones(len(X),bool) if q=="all" else sup==q; d=(R[a]-R[b])[m]; nz=d[d!=0]
            out["tests"].append(dict(a=a,b=b,group=q,n=int(m.sum()),diff=float(d.mean()),ci=ci(d),win=int((d<0).sum()),tie=int((d==0).sum()),loss=int((d>0).sum()),p=float(stats.wilcoxon(nz).pvalue) if len(nz)>5 else 1.0))
m=0; L=sorted(out["tests"],key=lambda t:t["p"])
for k,t in enumerate(L): m=max(m,min(1,t["p"]*(len(L)-k))); t["p_holm"]=m
for t in out["tests"]: print(f"{t['a']:18s} vs {t['b']:14s} {t['group']:8s} n={t['n']:3d} diff={t['diff']:+.4f} CI[{t['ci'][0]:+.4f},{t['ci'][1]:+.4f}] W/T/L {t['win']}/{t['tie']}/{t['loss']} p={t['p']:.2g} holm={t['p_holm']:.2g}")
json.dump(out,open("results/hidden_summary.json","w"),indent=1)
