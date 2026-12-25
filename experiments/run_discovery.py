"""Main discovery run. Runs 0-1 start from published baselines, runs 2-3 also get the tuned human baseline."""
import json,os,time
from ael import store
from ael.baselines import BASE
from ael.discover import discover,Pool
from ael.sandbox import pmap
B=int(os.environ.get("B",400000)); F="results/discovery.json"
def one(s):
    progs=[p for n,p in BASE.items() if p["loop"]]
    if s>=2: progs+=[t["prog"] for t in json.load(open("results/tuned_baseline.json"))["top"][:3]]
    R=discover(s,B,f"discovery-{s}",progs,log=lambda *a:print(*a,flush=True)); R["strategy"]="discover+tuned" if s>=2 else "discover+published"; return R
if __name__=="__main__":
    Pool(300); out=json.load(open(F)) if os.path.exists(F) else {}
    def done(k,s,v):
        if s!="ok": print("JOB",k,s,v,flush=True); return
        store.save_run("results/lab.sqlite",v); out[str(k)]={k2:v[k2] for k2 in("run_id","strategy","seconds","hist","weights","final")}|{"n":len(v["rows"])}; json.dump(out,open(F,"w"))
    pmap([(s,one,(s,),{}) for s in range(4) if str(s) not in out],on_result=done,wall=5400,cpu=5400); print("ALL DONE",flush=True)
