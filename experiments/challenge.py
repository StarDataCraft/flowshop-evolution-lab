"""Adversarial evaluation of the frozen algorithms (after the hidden test)."""
import json,time,sys,numpy as np
from ael import kernel,verify,dsl
from ael.instances import gen,mk
from ael.sandbox import pmap
from ael.baselines import BASE,FF
from ael.discover import StreamPool
from ael.simplify import ablate
F=json.load(open("results/frozen.json")); A={"evolved":F["champion"]["prog"],"evolved-simplified":F["simplified"]["prog"],"tuned IG":F["tuned"]["prog"],"IG_ALL (2017)":BASE["IG_ALL (2017)"],"IG_RS (2007)":BASE["IG_RS (2007)"]}; C={k:kernel.Compiled(p) for k,p in A.items()}
def insts(tag,N,sizes=((30,10),(50,10),(50,20),(80,10))): return [mk(f"{tag}{i}","u",gen("uniform",*sizes[i%len(sizes)],np.random.default_rng([tag,i]))) for i in range(N)]
def paired(V,a,b="tuned IG"):
    d=100*(V[a]/V[b]-1); r=np.random.default_rng(0); q=d[r.integers(0,len(d),(5000,len(d)))].mean(1); return dict(diff=float(d.mean()),ci=[float(x) for x in np.quantile(q,[.025,.975])])
def budgets(k):
    I=insts(777,40); S=6 if k<=1000 else 3; V={n:np.array([np.mean([kernel.run(c,x,s*1000+i,k=k)["reported"] for s in range(S)]) for i,x in enumerate(I)]) for n,c in C.items()}; return dict(k=k,**{n:paired(V,n) for n in C if n!="tuned IG"})
def wall():
    """Same milliseconds instead of same cells; run alone; interleaved order; warm-up discarded."""
    I=insts(778,40); V={n:np.zeros(len(I)) for n in C}
    for n,c in C.items(): kernel.run(c,I[0],0)
    for i,x in enumerate(I):
        tl=kernel.budget(x)*.55e-9
        for s in range(6):
            for n in np.random.default_rng([i,s]).permutation(list(C)): r=kernel.run(C[n],x,s*1000+i,tlim=tl); V[n][i]+=r["reported"]/6
    return {n:paired(V,n) for n in C if n!="tuned IG"}
def timing():
    """Median of 7 repeats after warm-up, per size; peak working-set bytes of the kernel's buffers."""
    out=[]
    for n,m in((20,10),(50,10),(100,10),(200,10),(100,20)):
        x=mk("t","t",gen("uniform",n,m,np.random.default_rng(1)))
        for a,c in list(C.items())+[("NEH",kernel.Compiled(BASE["NEH"]))]:
            T=[];r=None
            for j in range(8): t=time.perf_counter(); r=kernel.run(c,x,j); T.append(time.perf_counter()-t)
            T=sorted(T[1:]); out.append(dict(n=n,m=m,algo=a,ms=1e3*T[3],iqr=1e3*(T[5]-T[1]),ns_per_cell=1e9*T[3]/r["cells"],cells=r["cells"],bytes=3*(n+2)*(m+1)*4+(n+2)*4+8*(n+1)*4+10*(n+1)*8))
    return out
def attack(sign,seed):
    """Hill-climb a 20x5 instance to maximise (sign=+1) how much evolved loses to tuned IG, or (-1) the reverse."""
    r=np.random.default_rng(seed); p=gen("uniform",20,5,r)
    def gap(p,o=0): x=mk("a","a",np.ascontiguousarray(p,np.int32)); f=lambda n:np.mean([kernel.run(C[n],x,o+s,k=100)["reported"] for s in range(12)]); a,b=f("evolved-simplified"),f("tuned IG"); return sign*100*(a/b-1)
    g=gap(p); start=g
    for _ in range(500):
        q=p.copy(); 
        for _ in range(int(r.integers(1,4))): q[r.integers(20),r.integers(5)]=r.integers(1,100)
        h=gap(q)
        if h>=g: p,g=q,h
    x=mk("a","a",np.ascontiguousarray(p,np.int32)); v={n:float(np.mean([kernel.run(C[n],x,10**6+s,k=100)["reported"] for s in range(200)])) for n in("evolved-simplified","tuned IG")}
    return dict(sign=sign,start=float(start),found=float(g),fresh=sign*100*(v["evolved-simplified"]/v["tuned IG"]-1),p=p.tolist())
def abl():
    T=json.load(open("results/tuned_baseline.json"))["top"][0]["prog"]; P=StreamPool(300,T,salt=9100); b,L=ablate(P,F["simplified"]["prog"],blocks=range(12)); t=np.stack([P.block(kernel.Compiled(F["tuned"]["prog"]),q) for q in range(12)]).mean(0)
    return dict(base=b,tuned=float(t.mean()),rows=[{k:v for k,v in a.items() if k!="prog"} for a in L])
if __name__=="__main__":
    out={}
    def f(k,s,v): assert s=="ok",(k,v); out[str(k)]=v; print(k,"done",flush=True)
    pmap([("wall",wall,(),{}),],workers=1,on_result=f); pmap([("timing",timing,(),{})],workers=1,on_result=f)
    pmap([(f"budget{k}",budgets,(k,),{}) for k in(30,100,300,1000,3000)]+[("ablation",abl,(),{})]+[(f"attack{s:+d}-{i}",attack,(s,i),{}) for s in(1,-1) for i in range(4)],on_result=f)
    json.dump(out,open("results/challenge.json","w"),indent=1)
    print("wall",json.dumps(out["wall"]))
    for k in(30,100,300,1000,3000): print(json.dumps(out[f"budget{k}"]))
    for k,v in out.items():
        if k.startswith("attack"): print(k,{q:round(v[q],3) for q in("start","found","fresh")})
    print("ablation base",out["ablation"]["base"],"tuned",out["ablation"]["tuned"])
    for a in out["ablation"]["rows"]: print("  ",a)
    for t in out["timing"]: print({k:(round(v,3) if isinstance(v,float) else v) for k,v in t.items()})
