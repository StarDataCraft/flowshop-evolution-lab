"""Independent replication of versus_ff.py's headline (distilled vs tuned opponents): new OS salt, three budgets, plus Taillard and wall time."""
import json,os,numpy as np
from scipy import stats
from ael import kernel,verify
from ael.sandbox import pmap
from ael.instances import taillard_set
from confirm import inst
V=json.load(open("results/versus_ff.json"))["progs"]; A={k:V[k] for k in("minimal","tuned IG","tuned IG+FF","IG_ALL (2017)")}; C={k:kernel.Compiled(p) for k,p in A.items()}
def part(salt,r0,r1,k,S):
    out=[]
    for i in range(r0,r1):
        x=inst(salt,i); row=[]
        for c in C.values():
            v=[]
            for s in range(S): r=kernel.run(c,x,s*10**6+i,k=k); f,t=verify.check(x,r); assert f is None; v.append(t)
            row.append(float(np.mean(v)))
        out.append(row)
    return out
def tai(names):
    T=taillard_set(); o={}
    for a in names: o[a]=[100*(np.mean([verify.check(x,kernel.run(C[a],x,33_000_000+1000*s+i))[1] for s in range(20)])/x["ref"]-1) for i,x in enumerate(T)]
    return o
def cmp(M,a,b):
    N=list(A); d=100*(M[:,N.index(a)]/M[:,N.index(b)]-1); r=np.random.default_rng(0); q=d[r.integers(0,len(d),(5000,len(d)))].mean(1); return dict(a=a,b=b,n=len(d),diff=float(d.mean()),ci=[float(x) for x in np.quantile(q,[.025,.975])],p=float(stats.wilcoxon(d[d!=0]).pvalue),win=int((d<0).sum()),tie=int((d==0).sum()),loss=int((d>0).sum()))
if __name__=="__main__":
    F="results/replicate.json"; assert not os.path.exists(F); salt=int.from_bytes(os.urandom(6),"big"); G={}
    def f(k,s,v): assert s=="ok",v; G[k]=v; print(k,flush=True)
    J=[(("m",300,j),part,(salt,j*150,(j+1)*150,300,4),{}) for j in range(16)]+[(("m",100,j),part,(salt+1,j*150,(j+1)*150,100,4),{}) for j in range(8)]+[(("m",1000,j),part,(salt+2,j*60,(j+1)*60,1000,3),{}) for j in range(8)]+[(("t",a),tai,([a],),{}) for a in A]
    pmap(J,on_result=f); out=dict(salt=salt,tests={})
    for k in(300,100,1000):
        M=np.array([r for j in sorted(q[2] for q in G if q[0]=="m" and q[1]==k) for r in G[("m",k,j)]]); out["tests"][k]=[cmp(M,"minimal",b) for b in list(A)[1:]]
        for t in out["tests"][k]: print(k,json.dumps(t))
    T={a:G[("t",a)][a] for a in A}; out["taillard"]={a:float(np.mean(v)) for a,v in T.items()}; d=np.array(T["minimal"])-np.array(T["tuned IG"]); out["taillard_vs_tuned"]=dict(diff=float(d.mean()),p=float(stats.wilcoxon(d[d!=0]).pvalue),win=int((d<0).sum()),loss=int((d>0).sum())); print(out["taillard"],out["taillard_vs_tuned"]); json.dump(out,open(F,"w"),indent=1)
