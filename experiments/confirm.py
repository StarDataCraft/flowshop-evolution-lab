"""Post-hoc, high-power confirmatory test (1500 fresh instances, new OS salt) + wall-clock anomaly check + mechanism transfer. Run once."""
import json,os,sys,copy,numpy as np
from scipy import stats
from ael import kernel,verify,dsl
from ael.instances import gen,mk
from ael.sandbox import pmap
from ael.baselines import BASE
F=json.load(open("results/frozen.json")); F1=json.load(open("results/frozen_round1.json"))
def slackify(p):
    """The mechanism evolution kept: accept equal-makespan moves and break ties towards the position with most slack."""
    p=copy.deepcopy(p)
    for s in dsl.stmts(p):
        if s[0]=="LSINS": s[3]=1; s[4]=["neg",["SLACK"]]
    return p
A={"evolved":F["champion"]["prog"],"evolved-simplified":F["simplified"]["prog"],"round-1 champion":F1["champion"]["prog"],"tuned IG":F["tuned"]["prog"],"IG_ALL (2017)":BASE["IG_ALL (2017)"],"IG_RS (2007)":BASE["IG_RS (2007)"],"IG_RS + slack rule":slackify(BASE["IG_RS (2007)"]),"IG_ALL + slack rule":slackify(BASE["IG_ALL (2017)"])}
KIND=["uniform","uniform","uniform","jobcorr","machcorr","mixed","bimodal","sparse","heavy","lowvar"]
def inst(salt,i):
    g=np.random.default_rng([salt,i]); k=KIND[i%10]; return mk(f"c{i}",k,gen(k,int(g.integers(20,101)),int(g.integers(5,21)),g))
def part(salt,r0,r1,S):
    C={a:kernel.Compiled(p) for a,p in A.items()}; out=[]
    for i in range(r0,r1):
        x=inst(salt,i); row=[x["group"],x["n"],x["m"]]
        for a,c in C.items():
            v=[]
            for s in range(S):
                r=kernel.run(c,x,s*10**6+i); f,t=verify.check(x,r); assert f is None,(a,f); v.append(t)
            row.append(float(np.mean(v)))
        out.append((i,row))
    return out
def anomaly():
    from challenge import insts,C,paired
    I=insts(778,40); V={n:np.array([np.mean([kernel.run(c,x,s*1000+i)["reported"] for s in range(6)]) for i,x in enumerate(I)]) for n,c in C.items()}; J=insts(779,120); W={n:np.zeros(120) for n in("evolved","tuned IG")}
    for i,x in enumerate(J):
        for s in range(6):
            for n in np.random.default_rng([i,s]).permutation(["evolved","tuned IG"]): W[n][i]+=kernel.run(C[n],x,s*1000+i,tlim=kernel.budget(x)*.55e-9)["reported"]/6
    return dict(same_instances_cell_budget={n:paired(V,n) for n in C if n!="tuned IG"},wall_on_120_new=paired(W,"evolved"))
if __name__=="__main__":
    out={}
    def f(k,s,v): assert s=="ok",v; out[k]=v
    pmap([("anomaly",anomaly,(),{})],workers=1,on_result=f); print(json.dumps(out["anomaly"],indent=1),flush=True)
    N=1500; salt=int.from_bytes(os.urandom(6),"big"); parts={}
    def g(k,s,v): assert s=="ok",v; parts[k]=v
    pmap([(j,part,(salt,j*150,(j+1)*150,6),{}) for j in range(N//150)],on_result=g)
    rows=[r for _,r in sorted(q for v in parts.values() for q in v)]; M=np.array([r[3:] for r in rows]); kind=np.array([r[0] for r in rows]); names=list(A); rng=np.random.default_rng(0); T=[]
    for a,b in [("evolved","tuned IG"),("evolved-simplified","tuned IG"),("round-1 champion","tuned IG"),("evolved","IG_ALL (2017)"),("evolved","IG_RS (2007)"),("IG_RS + slack rule","IG_RS (2007)"),("IG_ALL + slack rule","IG_ALL (2017)"),("evolved","IG_ALL + slack rule")]:
        d=100*(M[:,names.index(a)]/M[:,names.index(b)]-1); q=d[rng.integers(0,N,(10000,N))].mean(1); T.append(dict(a=a,b=b,diff=float(d.mean()),ci=[float(x) for x in np.quantile(q,[.025,.975])],p=float(stats.wilcoxon(d[d!=0]).pvalue),win=int((d<0).sum()),tie=int((d==0).sum()),loss=int((d>0).sum()),by_kind={k:float(d[kind==k].mean()) for k in sorted(set(kind))}))
    m=0
    for k,t in enumerate(sorted(T,key=lambda t:t["p"])): m=max(m,min(1,t["p"]*(len(T)-k))); t["p_holm"]=m
    for t in T: print(json.dumps(t))
    json.dump(dict(n=N,salt=salt,anomaly=out["anomaly"],tests=T),open("results/confirm.json","w"),indent=1)
