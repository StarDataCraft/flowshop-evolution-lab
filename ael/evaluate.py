"""Benchmark runner used by the search. Sees development instances only."""
import json, pathlib, numpy as np
from . import kernel, verify
from .instances import dev, val
from .baselines import BASE
REF=pathlib.Path(__file__).resolve().parent.parent/"data/refs.json"
def refs(insts,name,k=6000,seeds=(101,102)):
    """Reference makespans: best of long IG_ALL runs (20x the candidate budget)."""
    d=json.load(open(REF)) if REF.exists() else {}
    if name not in d:
        d[name]=[min(kernel.run(BASE[b],x,s,k=k)["reported"] for b in("IG_ALL (2017)","IG_ALL +tie") for s in seeds) for x in insts]; json.dump(d,open(REF,"w"))
    for x,r in zip(insts,d[name]): x["ref"]=r
    return insts
class Evaluator:
    """spent counts instance-runs, the unit in which all strategies are budgeted."""
    def __init__(s,k=kernel.K_DEFAULT): s.I=refs(dev(),"dev"); s.k=k; s.spent=0; s.groups=np.array([x["group"] for x in s.I])
    def run(s,prog,idx=None,seed=0,trust=False):
        c=kernel.Compiled(prog); v=[]; fast=[]
        for i in(range(len(s.I)) if idx is None else idx):
            x=s.I[i]; r=kernel.run(c,x,1000*seed+i+1,k=s.k); s.spent+=1; f,t=verify.check(x,r)
            if r["rc"]: return dict(fail="NO_RESULT")
            if f and not (trust is True or trust==f): return dict(fail=f,inst=x["name"])
            y=r["reported"]; v.append(100*(y/x["ref"]-1)); fast.append(100*(r["ck"][0]/x["ref"]-1))
        v=np.array(v); return dict(fail=None,rpd=v,fast=float(np.mean(fast)))
