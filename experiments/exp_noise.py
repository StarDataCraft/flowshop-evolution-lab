"""Experiment 1b: is fitness noise what stops evolution from beating random search?
2x2-style: {random, evolved proposals} x {fixed-seed score, fresh-seed racing}; 80k instance-runs, 8 seeds, from scratch."""
import json,time,os,numpy as np
from ael import store
from ael.search import run_search
from ael.discover import discover
from ael.sandbox import pmap
from ael.evaluate import refs
from ael.instances import val
from exp_strategies import true_quality
B=80000; F="results/noise.json"
def one(arm,seed):
    rid=f"noise-{arm}-{seed}"
    if arm=="ga-fixed": R=run_search("ga",100+seed,B,rid,"noise")
    elif arm=="random-fixed": R=run_search("random",100+seed,B,rid,"noise")
    else: R=discover(100+seed,B,rid,[],propose="random" if arm=="random-fresh" else "evolve",log=lambda *_:None); R["experiment"]="noise"
    R["strategy"]=arm; p=R["final"][0][0]; v,b=true_quality(p,refs(val(),"val"),range(8))
    R["summary"]=dict(arm=arm,seed=seed,search_fit=R["final"][0][1],val=v,bad=b,candidates=len(R["rows"]),seconds=R["seconds"],champion=p); return R
if __name__=="__main__":
    from ael.discover import Pool; Pool(300)
    out=json.load(open(F)) if os.path.exists(F) else []; have={(q["arm"],q["seed"]) for q in out}; t=time.time()
    def done(k,s,v):
        if s!="ok": print("JOB",k,s,v,flush=True); return
        store.save_run("results/lab.sqlite",v); out.append(v["summary"]); json.dump(out,open(F,"w")); q=v["summary"]; print(f"{time.time()-t:.0f}s {q['arm']}-{q['seed']} fit={q['search_fit']:.3f} val={q['val']:.3f} n={q['candidates']}",flush=True)
    pmap([((a,s),one,(a,s),{}) for s in range(8) for a in("random-fixed","ga-fixed","random-fresh","evolve-fresh") if (a,s) not in have],on_result=done); print("ALL DONE",flush=True)
