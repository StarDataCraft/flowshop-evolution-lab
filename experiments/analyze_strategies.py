import json,numpy as np
from scipy import stats
Q=json.load(open("results/strategies.json")); A={}
for q in Q: A.setdefault(q["arm"],{})[q["seed"]]=q
rng=np.random.default_rng(0)
def ci(v): v=np.array(v); b=rng.choice(v,(10000,len(v))).mean(1); return [float(np.quantile(b,.025)),float(np.quantile(b,.975))]
out={"arms":{},"tests":[]}
for a,d in A.items():
    ok=[q for q in d.values() if q["val"] is not None]; G=lambda k:[q[k] for q in d.values() if q[k] is not None]
    r=dict(n=len(d),search_fit=float(np.mean(G("search_fit"))),dev=float(np.mean(G("dev"))) if ok else None,val=float(np.mean(G("val"))) if ok else None,val_ci=ci(G("val")) if ok else None,val_values=G("val"),
      val_bad=float(np.mean(G("val_bad"))),val_verified=float(np.mean(G("val_verified"))) if G("val_verified") else None,n_verified=len(G("val_verified")),candidates=float(np.mean(G("candidates"))),rejected=float(np.mean(G("rejected"))),
      spent_rejected=float(np.mean(G("spent_rejected"))),families=float(np.mean(G("families"))),repaired=float(np.mean(G("repaired"))),repaired_ok=float(np.mean(G("repaired_ok"))),seconds=float(np.mean(G("seconds"))))
    # mean anytime curve
    grid=np.linspace(1000,24000,24); C=[[next((f for s,f in reversed(q["curve"]) if s<=g),q["curve"][0][1]) for g in grid] for q in d.values()]; r["curve"]=[float(x) for x in np.mean(C,0)]; out["arms"][a]=r
    print(f"{a:13s} n={r['n']} search={r['search_fit']:.3f} dev={r['dev'] and round(r['dev'],3)} val={r['val'] and round(r['val'],3)} CI={r['val_ci'] and [round(x,3) for x in r['val_ci']]} bad={r['val_bad']:.2f} verified={r['val_verified'] and round(r['val_verified'],3)}({r['n_verified']}) cand={r['candidates']:.0f} rej={r['rejected']:.0f}/{r['spent_rejected']:.0f} fam={r['families']:.1f} rep={r['repaired_ok']:.0f}/{r['repaired']:.0f}")
P=[("random",a) for a in("mutation","ga","guided","islands","mapelites","nsga")]+[("mutation","ga"),("ga","guided"),("ga","islands"),("ga","mapelites"),("ga","nsga"),("ga","ga-repair")]
for a,b in P:
    x=np.array([A[a][s]["val"] for s in sorted(A[a])]); y=np.array([A[b][s]["val"] for s in sorted(A[b])]); u=stats.mannwhitneyu(x,y); out["tests"].append(dict(a=a,b=b,diff=float(x.mean()-y.mean()),p=float(u.pvalue),A12=float(u.statistic/len(x)/len(y))))
ps=sorted(range(len(P)),key=lambda i:out["tests"][i]["p"]); m=0
for k,i in enumerate(ps): m=max(m,min(1,out["tests"][i]["p"]*(len(P)-k))); out["tests"][i]["p_holm"]=m
for t in out["tests"]: print(f"{t['b']:10s} vs {t['a']:9s} improvement {t['diff']:+.3f}  p={t['p']:.4f} holm={t['p_holm']:.3f} P(better)={t['A12']:.2f}")
json.dump(out,open("results/strategies_summary.json","w"),indent=1)
