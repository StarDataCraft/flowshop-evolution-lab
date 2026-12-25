"""Experiment 5: do Pareto fronts found on development data survive on validation? Which trade-offs are real?"""
import json,numpy as np
from scipy import stats
from ael import kernel,dsl,verify
from ael.evaluate import refs
from ael.instances import val
from ael.baselines import BASE
from ael.sandbox import pmap
Q=json.load(open("results/strategies.json")); PR={}
for q in Q:
    if q["arm"]=="nsga":
        for f in q["front"]: PR[dsl.pid(f["p"])]=(f["p"],q["seed"])
def meas(ids):
    V=refs(val(),"val"); g=np.array([x["group"] for x in V]); o={}
    for i in ids:
        p=PR[i][0] if i in PR else BASE[i]; c=kernel.Compiled(p); a=np.zeros((4,len(V))); e=np.zeros((4,len(V))); ce=0; ok=True
        for s in range(4):
            for j,x in enumerate(V):
                r=kernel.run(c,x,61_000_000+1000*s+j); f,t=verify.check(x,r); ok&=f is None; a[s,j]=100*(r["reported"]/x["ref"]-1); e[s,j]=100*(r["ck"][0]/x["ref"]-1); ce+=r["cells"]/kernel.budget(x)/4/len(V)
        o[i]=dict(id=i,q=float(a.mean()),fast=float(e.mean()),worst=float(max(a.mean(0)[g==k].mean() for k in set(g))),sd=float(a.std(0).mean()),cx=dsl.complexity(p),work=ce,ok=ok)
    return o
if __name__=="__main__":
    R={}
    def f(k,s,v): assert s=="ok",v; R.update(v)
    I=list(PR)+list(BASE); pmap([(j,meas,(I[j::4],),{}) for j in range(4)],on_result=f)
    L=[R[i] for i in I if R[i]["ok"]]; K=("q","fast","worst","cx"); dom=lambda a,b:all(a[k]<=b[k] for k in K) and any(a[k]<b[k] for k in K)
    for x in L: x["front"]=not any(dom(y,x) for y in L); x["prog"]=PR[x["id"]][0] if x["id"] in PR else BASE[x["id"]]
    surv=[]
    for s in range(10):
        S=[R[i] for i in PR if PR[i][1]==s and R[i]["ok"]]; surv.append(np.mean([not any(dom(y,x) for y in S) for x in S]))
    rho={f"{a}~{b}":[float(z) for z in stats.spearmanr([x[a] for x in L],[x[b] for x in L])] for a,b in(("q","fast"),("q","worst"),("q","cx"),("q","sd"))}
    E=sorted([x for x in L if x["front"]],key=lambda x:x["q"]); json.dump(dict(points=L,survival=[float(s) for s in surv],rho=rho),open("results/pareto.json","w"),indent=1)
    print(len(PR),"front members; within-run survival on validation",np.round(surv,2),np.mean(surv)); print(rho)
    for x in E: print(x["id"],{k:round(x[k],3) for k in("q","fast","worst","cx","work","sd")})
