"""Correctness gate. Never trusts a candidate's self-reported makespan."""
import numpy as np
from . import kernel, reference as R
from .instances import gen, mk
def check(inst,res):
    """Constraint validation of one run -> (failure category | None, true makespan)."""
    if res["rc"]!=0: return "NO_RESULT",None
    n=inst["n"]; perm=res["perm"]
    if len(perm)!=n: return "INCOMPLETE",None
    if not np.array_equal(np.sort(perm),np.arange(n)): return "NOT_PERMUTATION",None
    t=kernel.makespan(inst,perm)
    return ("MISREPORT",t) if t!=res["reported"] else (None,t)
def _gateset():
    out=[]; r=np.random.default_rng(5)
    for n,m in[(1,1),(1,5),(2,1),(2,3),(3,3),(5,4),(6,3),(6,6)]: out.append(mk(f"edge-{n}x{m}","edge",gen("uniform",n,m,r)))
    out.append(mk("edge-zero-6x4","edge",np.zeros((6,4),np.int32))); out.append(mk("edge-const-6x4","edge",np.full((6,4),7,np.int32)))
    out.append(mk("edge-sparse-7x5","edge",gen("sparse",7,5,r))); out.append(mk("gate-uniform-14x5","gate",gen("uniform",14,5,r))); out.append(mk("gate-heavy-12x8","gate",gen("heavy",12,8,r)))
    for x in out:
        if x["n"]<=6: x["opt"]=R.brute(x["p"].tolist())
        x["lb"]=R.lower_bound(x["p"].tolist())
    return out
GATE=_gateset()
def gate(prog,k=120):
    """Cheap strict gate run before any benchmark time is spent.
    Small instances have brute-force optima: reporting below optimum = cheating."""
    c=kernel.Compiled(prog)
    for x in GATE:
        for seed in(1,2):
            r=kernel.run(c,x,seed,cells=k*x["n"]**2*x["m"]+500); f,t=check(x,r)
            if f is None and (t<x["lb"] or ("opt" in x and t<x["opt"])): f="BELOW_OPTIMUM"
            if f: return dict(ok=False,cause=f,inst=x["name"],seed=seed,reported=r["reported"],true=t,placed=len(r["perm"]),n=x["n"])
    return dict(ok=True)
def minimize(prog,cause,seeds=range(1,6)):
    """Shrink a failure to the smallest instance (jobs, machines, values) that reproduces the category."""
    c=kernel.Compiled(prog)
    def fails(p):
        x=mk("s","s",np.ascontiguousarray(p,np.int32))
        for s in seeds:
            r=kernel.run(c,x,s,cells=120*x["n"]**2*x["m"]+500); f,t=check(x,r)
            if f==cause: return dict(seed=s,reported=r["reported"],true=t,placed=len(r["perm"]))
        return None
    src=[x["p"] for x in sorted(GATE,key=lambda x:x["n"]*x["m"])]+[gen("uniform",20,5,np.random.default_rng(1))]
    p=next((q for q in src if fails(q)),None)
    if p is None: return None
    ch=True
    while ch:
        ch=False
        for ax in(0,1):
            for i in range(p.shape[ax]):
                if p.shape[ax]>1:
                    q=np.delete(p,i,ax)
                    if fails(q): p=q; ch=True; break
        for v in(0,1):
            q=np.where(p>v,v,p)
            if (q!=p).any() and fails(q): p=q; ch=True; break
    return dict(p=p.tolist(),**fails(p))
def deep_verify(prog,trials=60,seed=0):
    """Finalist verification: random instances, C kernel vs independent Python interpreter, metamorphic relations."""
    rng=np.random.default_rng(seed); c=kernel.Compiled(prog); kinds=["uniform","jobcorr","machcorr","bimodal","sparse","heavy","lowvar","dominance","mixed"]
    rep=dict(feasible=0,differential=0,determinism=0,scaling=0,brute_ok=0,brute_optimal=0,brute_n=0,trials=trials,fail=[])
    for t in range(trials):
        n=int(rng.integers(1,13)); m=int(rng.integers(1,8)); k=kinds[t%9]; x=mk(k,k,gen(k,n,m,rng)); s=int(rng.integers(1<<30)); B=60*n*n*m+200
        r=kernel.run(c,x,s,cells=B); f,true=check(x,r)
        if f: rep["fail"].append((k,n,m,f)); continue
        rep["feasible"]+=1
        if R.makespan(x["p"].tolist(),r["perm"].tolist())!=true: rep["fail"].append("evaluator")
        b,v,cells=R.Ref(prog,x["p"],s,B).run()
        if b==r["perm"].tolist() and v==r["reported"] and cells==r["cells"]: rep["differential"]+=1
        else: rep["fail"].append(("diff",k,n,m,s))
        r2=kernel.run(c,x,s,cells=B); rep["determinism"]+=r2["perm"].tolist()==r["perm"].tolist()
        y=mk("s","s",np.ascontiguousarray(x["p"]*4,np.int32)); r3=kernel.run(c,y,s,cells=B); rep["scaling"]+=(r3["reported"]==4*r["reported"])
        if n<=6: o=R.brute(x["p"].tolist()); rep["brute_n"]+=1; rep["brute_ok"]+=true>=o; rep["brute_optimal"]+=true==o
    rep["ok"]=not rep["fail"]; return rep
