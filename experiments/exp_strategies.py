"""Experiments 1, 2, 3, 5: nine arms x 10 seeds, identical budget of instance-runs, no baseline seeding."""
import sys,json,time,numpy as np
from ael import kernel,verify,store
from ael.search import run_search
from ael.sandbox import pmap
from ael.evaluate import refs,Evaluator
from ael.instances import dev,val
from ael.baselines import BASE
BUDGET=24000; SEEDS=range(10); DB="results/lab.sqlite"
ARMS={"random":{},"mutation":{},"ga":{},"guided":{},"islands":{},"mapelites":{},"nsga":{},"ga-weakgate":dict(strategy="ga",gate="weak"),"ga-ungated":dict(strategy="ga",gate="none"),"ga-repair":dict(strategy="ga",repair=True)}
def true_quality(p,I,seeds):
    """Fresh seeds, independent verification; infeasible or misreported runs count as failures."""
    v=[];bad=0
    for s in seeds:
        for i,x in enumerate(I):
            r=kernel.run(p,x,50_000_000+1000*s+i); f,t=verify.check(x,r)
            if f: bad+=1
            else: v.append(100*(t/x["ref"]-1))
    return (float(np.mean(v)) if v else None),bad/(len(I)*len(seeds))
def one(arm,seed):
    kw=dict(ARMS[arm]); st=kw.pop("strategy",arm); res=run_search(st,seed,BUDGET,f"{arm}-{seed}",experiment="strategies",**kw); res["strategy"]=arm
    D=refs(dev(),"dev"); V=refs(val(),"val"); p,fit=res["final"][0]
    dq,db=true_quality(p,D,range(8)); vq,vb=true_quality(p,V,range(8))
    # best *verified* program found, for the ungated arm: walk down the ranking until one passes the gate
    ver=next((i for i,(q,_) in enumerate(res["final"]) if verify.gate(q)["ok"]),None)
    vv=true_quality(res["final"][ver][0],V,range(8))[0] if ver is not None else None
    st=[q[7] for q in res["rows"]]; ev=lambda f:sum(q[13] for q in res["rows"] if f(q))
    res["summary"]=dict(arm=arm,seed=seed,search_fit=fit,dev=dq,dev_bad=db,val=vq,val_bad=vb,verified_rank=ver,val_verified=vv,candidates=len(st),ok=st.count("ok"),
        raced=st.count("raced-out"),rejected=sum(s.startswith("rejected") for s in st),spent_rejected=ev(lambda q:q[7].startswith("rejected")),families=res["families"],curve=res["curve"][::4]+res["curve"][-1:],champion=p,
        front=[dict(p=q) for q in res["front"]],repaired_ok=sum(1 for q in res["rows"] if q[5].startswith("repair") and q[7]=="ok"),repaired=sum(1 for q in res["rows"] if q[5].startswith("repair")),seconds=res["seconds"])
    return res
if __name__=="__main__":
    refs(dev(),"dev"); refs(val(),"val"); t=time.time()
    import os; out=json.load(open("results/strategies.json")) if os.path.exists("results/strategies.json") else []; have={(q["arm"],q["seed"]) for q in out}   # resumable
    def done(k,s,v):
        if s!="ok": print("JOB",k,s,v,flush=True); return
        store.save_run(DB,v); out.append(v["summary"]); json.dump(out,open("results/strategies.json","w")); q=v["summary"]
        print(f"{time.time()-t:6.0f}s {q['arm']}-{q['seed']} fit={q['search_fit']:.3f} dev={q['dev']} val={q['val']} n={q['candidates']} rej={q['rejected']}",flush=True)
    pmap([((a,s),one,(a,s),{}) for s in SEEDS for a in ARMS if (a,s) not in have],workers=2,on_result=done); print("ALL DONE",flush=True)
