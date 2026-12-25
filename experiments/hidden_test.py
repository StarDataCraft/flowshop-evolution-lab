"""ONE-SHOT hidden test. Refuses to run without a frozen file, or twice. Salt drawn from the OS only now."""
import json,os,hashlib,time,numpy as np
from ael import kernel,verify,store
from ael.baselines import BASE
from ael.instances import hidden,taillard_set
from ael.sandbox import pmap
from ael import reference as R
F=json.load(open("results/frozen.json")); OUT="results/hidden_raw.json"
ALG={"evolved":F["champion"]["prog"],"evolved-simplified":F["simplified"]["prog"],"tuned IG":F["tuned"]["prog"],**{n:BASE[n] for n in("NEH","ILS (swap kick)","IG_RS (2007)","IG_ALL (2017)","IG_ALL +tie")}}
NS=20
def job(names,salt):
    H=hidden(salt)+taillard_set(); out=[]
    for a in names:
        c=kernel.Compiled(ALG[a])
        for i,x in enumerate(H):
            for s in range(NS if ALG[a]["loop"] else 1):
                r=kernel.run(c,x,90_000_000+1000*s+i); f,t=verify.check(x,r)
                if s==0 and x["n"]<=100: assert R.makespan(x["p"].tolist(),r["perm"].tolist())==t
                out.append((a,x["name"],x["group"],s,t if f is None else None,f,r["ck"],r["cells"]))
    return out
def refjob(k,salt):
    H=hidden(salt); return {x["name"]:min(kernel.run(BASE[b],x,7+s,k=6000)["reported"] for b in("IG_ALL (2017)","IG_ALL +tie") for s in range(2)) for x in H[k::2]}
if __name__=="__main__":
    assert not os.path.exists(OUT),"hidden test already used"
    body=json.dumps({k:F[k] for k in("champion","simplified","tuned","all")} ,sort_keys=True)
    salt=int.from_bytes(os.urandom(6),"big"); print("salt",salt,time.strftime("%F %T"),"frozen",F["frozen_at"],flush=True); got=[];ref={}
    def f(k,s,v):
        assert s=="ok",v
        if k[0]=="r": ref.update(v)
        else: got.extend(v)
        print(k,"done",flush=True)
    N=list(ALG); pmap([(("a",n),job,([n],salt),{}) for n in N]+[(("r",k),refjob,(k,salt),{}) for k in(0,1)],on_result=f)
    json.dump(dict(salt=salt,drawn_at=time.strftime("%F %T"),frozen_sha=F["sha256"],ref=ref,rows=got),open(OUT,"w"))
    c=store.connect("results/lab.sqlite"); c.executemany("INSERT INTO evals VALUES('hidden',?,?,?,?,?,?,?,?)",[(a,x,g,s,t,ref.get(x),ce,f) for a,x,g,s,t,f,ck,ce in got]); c.commit()
