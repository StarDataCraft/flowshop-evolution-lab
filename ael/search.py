"""Search strategies under one shared budget (instance-runs).

random   : independent samples
mutation : steady-state EA, mutation only
ga       : + recombination
guided   : ga + racing (early discard) + adaptive operator weights + elite re-evaluation on fresh seeds
islands  : 4 ga islands with rare migration (diversity by isolation)
mapelites: ga whose parents/survivors come from one elite per structural family (diversity by niche)
nsga     : non-dominated sorting on (quality, early quality, worst group, complexity)
"""
import random, time, numpy as np
from . import dsl, operators as O, verify
from .evaluate import Evaluator
POP=24
def run_search(strategy,seed,budget,run_id,experiment="",gate="strict",repair=False,seeds_progs=None,config=None,pop=POP):
    t0=time.time(); r=random.Random(seed*7919+17); E=Evaluator(); rows=[]; fails=[]; seen={}; pops=[[] for _ in range(4 if strategy=="islands" else 1)]
    elites={}; w={n:1.0 for n in O.MUTATIONS}; trust={"none":True,"weak":"MISREPORT"}.get(gate,False); tried_rep=set(); queue=[(p,None,None,["seed"]) for p in (seeds_progs or [])]
    best_curve=[]; best=[float("inf")]
    ninit=pop
    def log(p,a,b,ops,status,res,cost,selff=None):
        i=len(rows); fit=worst=fast=None
        if res is not None: v=res["rpd"]; fit=float(v.mean()); fast=res["fast"]; worst=float(max(v[E.groups[:len(v)]==g].mean() for g in set(E.groups[:len(v)])))
        rows.append((run_id,i,dsl.pid(p),a,b,",".join(ops),dsl.family(p),status,fit,selff,fast,worst,dsl.complexity(p),cost,dsl.canon(p)))
        return dict(p=p,id=dsl.pid(p),fit=fit,fast=fast,worst=worst,cx=dsl.complexity(p),fam=dsl.family(p),n=1,sum=fit)
    def consider(p,a=None,b=None,ops=("random",),thr=None):
        """GENERATE -> VERIFY -> BENCHMARK. Returns individual or None."""
        i=dsl.pid(p)
        if i in seen: return None
        seen[i]=1; s0=E.spent
        def failed(cause,detail):
            rep=None
            if repair and (i not in tried_rep):
                q=O.repair(p,cause); tried_rep.add(i)
                if q: rep=dsl.pid(q[0]); queue.append((q[0],i,None,q[1]))
            fails.append((run_id,i,cause,str(detail),rep)); log(p,a,b,ops,"rejected:"+cause,None,E.spent-s0)
        if gate=="strict":
            g=verify.gate(p); E.spent+=1   # 26 tiny runs, charged as one instance-run (measured cost is below that)
            if not g["ok"]: failed(g["cause"],{k:g[k] for k in("inst","seed","reported","true","placed","n")}); return None
        if thr is not None:   # racing on 8 stratified instances
            q=E.run(p,idx=RACE,trust=trust)
            if q["fail"]: failed(q["fail"],q.get("inst")); return None
            if q["rpd"].mean()>thr: rows.append((run_id,len(rows),i,a,b,",".join(ops),dsl.family(p),"raced-out",None,None,None,None,dsl.complexity(p),E.spent-s0,dsl.canon(p))); return None
            rest=[j for j in range(len(E.I)) if j not in RACE]; q2=E.run(p,idx=rest,trust=trust)
            if q2["fail"]: failed(q2["fail"],q2.get("inst")); return None
            v=np.empty(len(E.I)); v[RACE]=q["rpd"]; v[rest]=q2["rpd"]; res=dict(rpd=v,fast=(q["fast"]*len(RACE)+q2["fast"]*len(rest))/len(E.I))
            x=log(p,a,b,ops,"ok",res,E.spent-s0); x["race"]=float(q["rpd"].mean())
        else:
            res=E.run(p,trust=trust)
            if res["fail"]: failed(res["fail"],res.get("inst")); return None
            x=log(p,a,b,ops,"ok",res,E.spent-s0); x["race"]=float(res["rpd"][RACE].mean())
        if x["fit"]<best[0]: best[0]=x["fit"]
        best_curve.append((E.spent,best[0])); return x
    RACE=[0,3,5,7,10,13,16,20]
    def tour(P,k=3): return min(r.sample(P,min(k,len(P))),key=lambda x:x["fit"])
    def put(P,x):
        P.append(x)
        if len(P)>pop//len(pops): P.remove(max(P,key=lambda y:y["fit"]))
    n=0
    while E.spent<budget:
        n+=1
        if queue: p,a,b,ops=queue.pop(0); x=consider(p,a,b,ops)
        elif strategy=="random" or n<=ninit+len(seeds_progs or []): x=consider(dsl.rand_program(r)); a=None
        else:
            P=pops[n%len(pops)] if strategy=="islands" else pops[0]
            if strategy=="mapelites": P=list(elites.values())
            if len(P)<2: x=consider(dsl.rand_program(r)); a=None
            else:
                sel=(lambda:r.choice(P)) if strategy=="mapelites" else (lambda:nsga_t(r,P)) if strategy=="nsga" else (lambda:tour(P))
                A=sel(); B=None; a=A
                if strategy!="mutation" and r.random()<.4: B=sel(); p,ops=O.crossover(r,A["p"],B["p"])
                else: p,ops=O.mutate(r,A["p"],w if strategy=="guided" else None)
                thr=None
                if strategy=="guided" and len(P)>=pop//2: thr=float(np.quantile([y["race"] for y in P],.9))+.1
                x=consider(p,A["id"],B["id"] if B else None,ops,thr)
                if strategy=="guided":
                    good=x is not None and x["fit"]<A["fit"]
                    for o in ops:
                        if o in w: w[o]=max(.15,.97*w[o]+(.6 if good else 0))
        if x is None: continue
        if strategy=="mapelites":
            y=elites.get(x["fam"]); 
            if y is None or x["fit"]<y["fit"]: elites[x["fam"]]=x
            if len(elites)>pop: del elites[max(elites,key=lambda k:elites[k]["fit"])]
        elif strategy=="nsga":
            pops[0].append(x)
            if len(pops[0])>pop: pops[0]=nsga_cut(pops[0],pop)
        elif strategy!="random":
            k=n%len(pops); put(pops[k],x)
            if strategy=="islands" and n%150==0: put(pops[(k+1)%4],min(pops[k],key=lambda y:y["fit"]) if pops[k] else x)
        if strategy=="guided" and n%25==0 and pops[0]:
            e=min(pops[0],key=lambda y:y["fit"])
            if e["n"]<5:   # winner's-curse control: average the leader over a fresh seed
                q=E.run(e["p"],seed=e["n"]); 
                if not q["fail"]: e["sum"]+=float(q["rpd"].mean()); e["n"]+=1; e["fit"]=e["sum"]/e["n"]
    final=(list(elites.values()) if strategy=="mapelites" else [x for P in pops for x in P]) if strategy!="random" else []
    if strategy=="random":
        final=[dict(p=__import__("json").loads(q[14]),fit=q[8]) for q in sorted([q for q in rows if q[7]=="ok"],key=lambda q:q[8])[:pop]]
    final=sorted(final,key=lambda y:y["fit"])
    return dict(run_id=run_id,experiment=experiment,strategy=strategy,seed=seed,budget=budget,config=config or dict(gate=gate,repair=repair,pop=pop),seconds=time.time()-t0,rows=rows,fails=fails,curve=best_curve,
        final=[(x["p"],x["fit"]) for x in final],front=[x["p"] for x in (nsga_front(pops[0]) if strategy=="nsga" else [])],families=len({x["fam"] if "fam" in x else dsl.family(x["p"]) for x in final}))
# ---- NSGA-II pieces
def objs(x): return (x["fit"],x["fast"],x["worst"],x["cx"])
def dom(a,b): A,B=objs(a),objs(b); return all(p<=q for p,q in zip(A,B)) and A!=B
def rank(P):
    left=list(P); k=0
    while left:
        F=[x for x in left if not any(dom(y,x) for y in left)]
        for x in F: x["rk"]=k; x["cd"]=0.0
        for o in range(4):
            F.sort(key=lambda x:objs(x)[o]); lo,hi=objs(F[0])[o],objs(F[-1])[o]; F[0]["cd"]=F[-1]["cd"]=9e9
            for i in range(1,len(F)-1): F[i]["cd"]+=(objs(F[i+1])[o]-objs(F[i-1])[o])/((hi-lo) or 1)
        left=[x for x in left if "rk" not in x or x["rk"]!=k or x not in F]; k+=1
def nsga_cut(P,n):
    for x in P: x.pop("rk",None)
    rank(P); return sorted(P,key=lambda x:(x["rk"],-x["cd"]))[:n]
def nsga_t(r,P):
    a,b=r.sample(P,2)
    if "rk" not in a or "rk" not in b: return min(a,b,key=lambda x:x["fit"])
    return a if (a["rk"],-a["cd"])<(b["rk"],-b["cd"]) else b
def nsga_front(P): return [x for x in P if not any(dom(y,x) for y in P)]
