"""Select finalists on validation, then freeze them (hash + timestamp) BEFORE any hidden instance exists."""
import json,time,hashlib,numpy as np
from ael import dsl,verify,kernel
from ael.discover import StreamPool
from ael.simplify import simplify
from ael.evaluate import refs
from ael.instances import val2
from ael.sandbox import pmap
V=refs(val2(),"val2"); S=range(24)
def onval(p):
    c=kernel.Compiled(p); M=np.zeros((len(S),len(V)))
    for a,s in enumerate(S):
        for i,x in enumerate(V):
            r=kernel.run(c,x,70_000_000+1000*s+i); f,t=verify.check(x,r); assert f is None,f; M[a,i]=100*(t/x["ref"]-1)
    return M.mean(0)
def simp(p): P=StreamPool(300,json.load(open('results/tuned_baseline.json'))['top'][0]['prog']); q,b,A=simplify(P,p,log=lambda m:print(m,flush=True)); return dict(prog=q,dev=b,ablation=[{k:v for k,v in a.items() if k!="prog"} for a in A])
if __name__=="__main__":
    D=json.load(open("results/discovery.json")); T=json.load(open("results/tuned_baseline.json"))["top"]; C=[]
    for r,d in D.items():
        for p,f,n in [q for q in d["final"] if q[2]>=12][:8]: C.append(dict(name=f"evo-{r}-{dsl.pid(p)}",kind="evolved",run=r,dev=f,prog=p))
    for t in T: C.append(dict(name="tuned-"+dsl.pid(t["prog"]),kind="tuned",dev=t["dev"],prog=t["prog"],cfg=t["cfg"]))
    vec={}
    def f(k,s,v): assert s=="ok",v; vec[k]=v
    pmap([(c["name"],onval,(c["prog"],),{}) for c in C],on_result=f)
    for c in C: c["val"]=float(vec[c["name"]].mean())
    C.sort(key=lambda c:c["val"])
    for c in C: print(f"{c['name']:26s} dev={c['dev']:.4f} val={c['val']:.4f} cx={dsl.complexity(c['prog'])}",flush=True)
    champ=next(c for c in C if c["kind"]=="evolved"); tuned=next(c for c in C if c["kind"]=="tuned"); got={}
    pmap([("s",simp,(champ["prog"],),{})],on_result=lambda k,s,v:got.update(s=s,v=v)); assert got["s"]=="ok",got["v"]
    sm=got["v"]; sm["val"]=float(onval(sm["prog"]).mean()); print("simplified val",sm["val"]); print(dsl.pretty(champ["prog"])); print("----"); print(dsl.pretty(sm["prog"]))
    F=dict(champion=champ,simplified=sm,tuned=tuned,all=C); body=json.dumps(F,sort_keys=True); F["sha256"]=hashlib.sha256(body.encode()).hexdigest(); F["frozen_at"]=time.strftime("%F %T")
    json.dump(F,open("results/frozen.json","w"),indent=1); print("FROZEN",F["sha256"],F["frozen_at"])
    for n in("champion","simplified"): d=verify.deep_verify(F[n]["prog"],trials=300); print(n,d); F[n]["verify"]=d
    json.dump(F,open("results/frozen.json","w"),indent=1)
