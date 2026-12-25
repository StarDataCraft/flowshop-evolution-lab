"""Workloads. The hidden test set is not constructible from this module alone:
it needs a salt that is drawn from os.urandom only after finalists are frozen."""
import json, pathlib, numpy as np
ROOT=pathlib.Path(__file__).resolve().parent.parent
def gen(kind,n,m,rng):
    U=lambda lo,hi,s=(n,m): rng.integers(lo,hi+1,size=s)
    if kind=="uniform": p=U(1,99)
    elif kind=="jobcorr": c=U(20,80,(n,1)); p=c+U(-19,19)
    elif kind=="machcorr": c=U(20,80,(1,m)); p=c+U(-19,19)
    elif kind=="mixed": p=U(10,50,(n,1))+U(0,30,(1,m))+U(0,19)
    elif kind=="bimodal": p=np.where(rng.random((n,m))<.7,U(1,20),U(80,99))
    elif kind=="sparse": p=np.where(rng.random((n,m))<.4,0,U(1,99))
    elif kind=="lowvar": p=U(90,99)
    elif kind=="heavy": p=np.minimum(999,np.ceil(10*(1+rng.pareto(1.5,(n,m))))).astype(int)
    elif kind=="dominance": p=U(1,30)+np.linspace(0,60,m).astype(int)[None,:]
    else: raise KeyError(kind)
    return np.ascontiguousarray(p,dtype=np.int32)
def taillard(n,m,seed):
    p=np.zeros((n,m),np.int32)
    for i in range(m):
        for j in range(n):
            k=seed//127773; seed=16807*(seed%127773)-k*2836
            if seed<0: seed+=2147483647
            p[j,i]=1+int(seed/2147483647*99)
    return p
def mk(name,group,p): return {"name":name,"group":group,"n":p.shape[0],"m":p.shape[1],"p":p}
def _set(tag,seed,spec):
    out=[]
    for g,k,n,m,c in spec:
        for i in range(c):
            rng=np.random.default_rng([seed,len(out)]); out.append(mk(f"{tag}-{k}-{n}x{m}-{i}",g,gen(k,n,m,rng)))
    return out
def val2():
    """Round-2 validation: 96 fresh instances, sizes not aligned with any development grid."""
    return _set("val2",23,[(k,k,n,m,c) for k,c in(("uniform",12),("jobcorr",6),("machcorr",6)) for n,m in[(25,8),(45,12),(60,10),(35,20)]])
DEV_SIZES=[(20,10),(30,10),(50,10),(20,20),(30,5),(40,15)]
def dev(): return _set("dev",11,[("uniform","uniform",n,m,2) for n,m in DEV_SIZES]+[("jobcorr","jobcorr",n,m,1) for n,m in DEV_SIZES]+[("machcorr","machcorr",n,m,1) for n,m in DEV_SIZES])
def dev_big():
    """Development set of the main discovery run and of baseline tuning: dev + 36 more draws from the same generators."""
    return dev()+_set("devb",12,[("uniform","uniform",n,m,4) for n,m in DEV_SIZES]+[("jobcorr","jobcorr",n,m,1) for n,m in DEV_SIZES]+[("machcorr","machcorr",n,m,1) for n,m in DEV_SIZES])
def val(): return _set("val",22,[(k,k,n,m,c) for k,c in(("uniform",4),("jobcorr",2),("machcorr",2)) for n,m in[(25,8),(45,12),(60,10),(35,20)]])
def hidden(salt:int):
    T=[]
    T+=[("iid",k,n,m,c) for k,c in(("uniform",3),("jobcorr",1),("machcorr",1)) for n,m in DEV_SIZES]
    T+=[("larger","uniform",n,m,5) for n,m in[(100,10),(100,20),(150,10),(200,10)]]
    T+=[("smaller","uniform",n,m,5) for n,m in[(8,5),(10,10),(12,20),(15,5)]]
    T+=[("shift:"+k,k,n,m,3) for k in("bimodal","sparse","lowvar","heavy","dominance","mixed") for n,m in[(30,10),(50,20),(80,8)]]
    return _set("hid",salt,T)
def taillard_set(max_n=200):
    d=json.load(open(ROOT/"data/taillard.json")); out=[]; k=0
    for g in d["groups"]:
        for s,u in zip(g["seeds"],g["ub"]):
            k+=1
            if g["n"]<=max_n: x=mk(f"ta{k:03d}",f"taillard {g['n']}x{g['m']}",taillard(g["n"],g["m"],s)); x["ref"]=u; out.append(x)
    return out
