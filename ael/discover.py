"""Main discovery run: niche-preserving steady-state EA with statistical racing.

A child is measured on a fixed schedule of (instance, seed) blocks and dropped as
soon as a paired test says it is worse than the population's median elite. Members
that survive keep receiving blocks on *fresh* seeds, so rank reflects expected
performance rather than one lucky seed. Baselines are part of the initial population.
"""
import random,time,json,numpy as np
from . import dsl,operators as O,verify,kernel
from .instances import dev_big
from .evaluate import refs
BLOCK=60
class Pool:
    def __init__(s,k): s.I=refs(dev_big(),"dev_big"); s.k=k; s.spent=0
    def block(s,c,b,idx=None):
        """One block = all 60 instances with block-specific seeds; common random numbers across candidates."""
        out=[]
        for i in(idx if idx is not None else range(len(s.I))):
            x=s.I[i]; r=kernel.run(c,x,10_000*b+i+1,k=s.k); s.spent+=1; f,t=verify.check(x,r)
            if f: raise ValueError(f)
            out.append(100*(t/x["ref"]-1))
        return np.array(out)
class StreamPool:
    """Round 2: every block is a fresh draw of 60 instances (sizes and matrices), so instances cannot be memorised.
    Scores are % makespan difference to an anchor (tuned IG, mean of 3 seeds) on the same instance; negative = better."""
    KIND=["uniform","uniform","jobcorr","uniform","machcorr"]
    def __init__(s,k,anchor,salt=3000): s.k=k; s.spent=0; s.anchor=kernel.Compiled(anchor); s.salt=salt; s.B={}
    def data(s,b):
        if b not in s.B:
            from .instances import gen,mk
            L=[]
            for i in range(BLOCK):
                g=np.random.default_rng([s.salt,b,i]); n=int(g.integers(20,61)); m=int(g.integers(5,21)); k=s.KIND[i%5]; x=mk(f"stream{b}-{i}",k,gen(k,n,m,g))
                x["ref"]=float(np.mean([kernel.run(s.anchor,x,555+j,k=s.k)["reported"] for j in range(3)])); L.append(x)
            s.B[b]=L
        return s.B[b]
    def block(s,c,b,idx=None):
        out=[]; I=s.data(b)
        for i in(idx if idx is not None else range(BLOCK)):
            x=I[i]; r=kernel.run(c,x,10_000*b+i+1,k=s.k); s.spent+=1; f,t=verify.check(x,r)
            if f: raise ValueError(f)
            out.append(100*(t/x["ref"]-1))
        return np.array(out)
def discover(seed,budget,run_id,seeds_progs,k=300,pop=30,niche_cap=5,maxb=12,log=print,propose='evolve',pool=None):
    r=random.Random(seed*104729+5); P=pool or Pool(k); clones=0; rows=[]; fails=[]; seen=set(); pops=[]; t0=time.time(); w={n:1.0 for n in O.MUTATIONS}; hist=[]
    HEAD=[i for i in range(0,BLOCK,4)]; TAIL=[i for i in range(BLOCK) if i not in HEAD]
    def row(p,a,b,ops,status,fit,cost): rows.append((run_id,len(rows),dsl.pid(p),a,b,",".join(ops),dsl.family(p),status,fit,None,None,None,dsl.complexity(p),cost,dsl.canon(p)))
    def score(x): return float(np.mean([b.mean() for b in x["b"]]))
    def grow(x,to):
        while len(x["b"])<to: x["b"].append(P.block(x["c"],len(x["b"])))
    def promote(x,to):
        """Grow an incumbent elite; a latent correctness bug found this late evicts it and is archived."""
        try: grow(x,to); return True
        except ValueError as e:
            fails.append((run_id,x["id"],"LATE_"+str(e),f"passed gate and {len(x['b'])} full blocks, then failed on fresh seeds",None)); pops[:]=[y for y in pops if y is not x]; return False
    def worse(x,y,z):
        n=min(len(x["b"]),len(y["b"])); d=np.concatenate(x["b"][:n])-np.concatenate(y["b"][:n]); se=d.std()/np.sqrt(len(d))+1e-9; return d.mean()>z*se
    def consider(p,a,b,ops,force=False):
        nonlocal clones
        i=dsl.pid(p)
        if i in seen: return None
        seen.add(i); s0=P.spent; g=verify.gate(p); P.spent+=1
        if not g["ok"]:
            q=O.repair(p,g["cause"]); fails.append((run_id,i,g["cause"],json.dumps({k:g[k] for k in("inst","seed","reported","true","placed","n")}),dsl.pid(q[0]) if q else None)); row(p,a,b,ops,"rejected:"+g["cause"],None,1)
            return consider(q[0],i,None,q[1]) if q and r.random()<.5 else None
        x=dict(p=p,c=kernel.Compiled(p),id=i,b=[],fam=dsl.family(p),cx=dsl.complexity(p))
        try:
            med=sorted(pops,key=score)[len(pops)//2] if len(pops)>=10 and not force else None
            h=P.block(x["c"],0,HEAD)
            if pool is not None and any(np.array_equal(y["b"][0][HEAD],h) and y["cx"]<=x["cx"] for y in pops): clones+=1; row(p,a,b,ops,"clone",None,P.spent-s0); return None
            if med is not None:
                d=h-med["b"][0][HEAD]
                if d.mean()>1.0*d.std()/np.sqrt(len(d))+1e-9: row(p,a,b,ops,"raced-out",None,P.spent-s0); return None
            v=np.empty(BLOCK); v[HEAD]=h; v[TAIL]=P.block(x["c"],0,TAIL); x["b"].append(v)
            if med is not None:
                for n in(1,2,3):
                    grow(x,n); 
                    if worse(x,med,1.0): row(p,a,b,ops,"raced-out",score(x),P.spent-s0); return None
            else: grow(x,2)
        except ValueError as e: fails.append((run_id,i,str(e),"benchmark",None)); row(p,a,b,ops,"rejected:"+str(e),None,P.spent-s0); return None
        if pool is not None:   # behavioural de-duplication: keep only the simplest of programs that act identically
            tw=next((y for y in pops if np.array_equal(y["b"][0],x["b"][0])),None)
            if tw is not None:
                clones+=1
                if x["cx"]<tw["cx"]: x["b"]=tw["b"]; pops[:]=[y for y in pops if y is not tw]; row(p,a,b,ops,"clone-simpler",score(x),P.spent-s0); pops.append(x)
                else: row(p,a,b,ops,"clone",score(x),P.spent-s0)
                return None
        row(p,a,b,ops,"ok",score(x),P.spent-s0); pops.append(x); return x
    def trim():
        pops.sort(key=score)
        cnt={}; keep=[]
        for x in pops:
            c=cnt.get(x["fam"],0)
            if c<niche_cap: keep.append(x); cnt[x["fam"]]=c+1
        pops[:]=keep[:pop]
    for p in seeds_progs: consider(p,None,None,["baseline"],force=True)
    for _ in range(pop): consider(dsl.rand_program(r),None,None,["random"],force=True)
    trim(); n=0
    while P.spent<budget:
        n+=1; A=min(r.sample(pops,min(3,len(pops))),key=score); B=None
        if propose=='random': p,ops=dsl.rand_program(r),["random"]; A=None   # ablation: identical evaluation machinery, no inheritance
        elif r.random()<.35: B=min(r.sample(pops,min(3,len(pops))),key=score); p,ops=O.crossover(r,A["p"],B["p"])
        elif r.random()<.05: p,ops=dsl.rand_program(r),["random"]
        else: p,ops=O.mutate(r,A["p"],w)
        x=consider(p,A["id"] if A else None,B["id"] if B else None,ops)
        for o in ops:
            if o in w: w[o]=max(.15,.98*w[o]+(.5 if x is not None and A and score(x)<=score(A) else 0))
        if x is not None: trim()
        if n%10==0:   # promote: more fresh-seed evidence for the current leaders
            for y in sorted(pops,key=score)[:6]:
                if len(y["b"])<maxb: promote(y,len(y["b"])+1)
            trim()
        if n%100==0: L=min((y for y in pops if len(y["b"])>=4),key=score,default=pops[0]); hist.append((P.spent,score(L),len({y["fam"] for y in pops}))); log(f"{run_id} n={n} spent={P.spent} best={score(L):.4f} blocks={len(L['b'])} fams={hist[-1][2]} {time.time()-t0:.0f}s")
    for y in sorted(pops,key=score)[:12]: promote(y,maxb)
    pops.sort(key=score)
    return dict(run_id=run_id,experiment="discovery",strategy="discover",seed=seed,budget=budget,config=dict(k=k,pop=pop,niche_cap=niche_cap),seconds=time.time()-t0,rows=rows,fails=fails,hist=hist,clones=clones,weights=w,final=[(y["p"],score(y),len(y["b"])) for y in pops])
