"""Closes gap 1 of the report: the published idle-time tie-breaking rule (FF, 2014) as an opponent.
FF gets every reading of the paper and its own parameter tuning on development data; then ONE test on 1,500 new instances."""
import json,os,itertools,copy,numpy as np
from scipy import stats
from ael import kernel,verify,dsl
from ael.baselines import ig,BASE
from ael.discover import StreamPool
from ael.sandbox import pmap
from confirm import inst,A as OLD
F=json.load(open("results/frozen.json")); ANCH=json.load(open("results/tuned_baseline.json"))["top"][0]["prog"]
def ff(d,T,pa,rule,neu):
    p=ig(d,T,bool(pa),[rule])
    for s in dsl.stmts(p):
        if s[0]=="LSINS": s[3]=neu
    return p
L=["LSINS",0,0,1,["neg",["SLACK"]],None]
MIN={"init":[["SORT",["TOT"]],["INSERT",0,0,None],L],"loop":[["REMOVE",0,["c",2],None],["EVAL"],["LSINS",0,1,0,None,None],["INSERT",0,0,None],L,["ACCEPT",["c",-1]]]}
CF=[dict(d=d,T=T,partial=pa,rule=r,neutral=n) for d,T,pa,r,n in itertools.product([1,2,4,6,8],[.2,.4,.7],[0,1],["FF","FFK"],[0,1])]
def dev(ids,b0,b1): P=StreamPool(300,ANCH,salt=5200); return {i:[float(P.block(kernel.Compiled(ff(*CF[i].values())),b).mean()) for b in range(b0,b1)] for i in ids}
def part(salt,r0,r1,algs):
    C={a:kernel.Compiled(p) for a,p in algs.items()}; out=[]
    for i in range(r0,r1):
        x=inst(salt,i); row=[]
        for c in C.values():
            v=[]
            for s in range(6): r=kernel.run(c,x,s*10**6+i); f,t=verify.check(x,r); assert f is None; v.append(t)
            row.append(float(np.mean(v)))
        out.append((i,row))
    return out
if __name__=="__main__":
    assert not os.path.exists("results/versus_ff.json"),"already used"
    sc={i:[] for i in range(len(CF))}; al=list(sc)
    for b0,b1,k in((0,2,40),(2,6,12),(6,16,5)):
        g={}
        def f(k_,s,v): assert s=="ok",v; g.update(v)
        pmap([(j,dev,(al[j::2],b0,b1),{}) for j in(0,1)],on_result=f)
        for i in al: sc[i]+=g[i]
        al=sorted(al,key=lambda i:np.mean(sc[i]))[:k]
    for i in al: print("dev",CF[i],round(np.mean(sc[i]),4))
    best=CF[al[0]]
    algs={"evolved":F["champion"]["prog"],"evolved-simplified":F["simplified"]["prog"],"minimal":MIN,"tuned IG":F["tuned"]["prog"],"IG_RS (2007)":BASE["IG_RS (2007)"],"IG_ALL (2017)":BASE["IG_ALL (2017)"],
      "IG_RS+FF (2014)":ff(4,.4,0,"FF",0),"IG_RS+FF (k<n)":ff(4,.4,0,"FFK",0),"IG_ALL+FF":ff(2,.7,1,"FF",0),"tuned IG+FF":ff(*best.values())}
    for a,p in algs.items(): assert verify.gate(p)["ok"],a
    salt=int.from_bytes(os.urandom(6),"big"); parts={}
    def g2(k,s,v): assert s=="ok",v; parts[k]=v
    pmap([(j,part,(salt,j*150,(j+1)*150,algs),{}) for j in range(10)],on_result=g2)
    M=np.array([r for _,r in sorted(q for v in parts.values() for q in v)]); N=list(algs); rng=np.random.default_rng(0); T=[]
    P=[("evolved",b) for b in N if b!="evolved"]+[("minimal",b) for b in("tuned IG","IG_ALL (2017)","IG_RS+FF (2014)","tuned IG+FF")]
    for a,b in P:
        d=100*(M[:,N.index(a)]/M[:,N.index(b)]-1); q=d[rng.integers(0,1500,(10000,1500))].mean(1); T.append(dict(a=a,b=b,diff=float(d.mean()),ci=[float(x) for x in np.quantile(q,[.025,.975])],p=float(stats.wilcoxon(d[d!=0]).pvalue),win=int((d<0).sum()),tie=int((d==0).sum()),loss=int((d>0).sum())))
    m=0
    for k,t in enumerate(sorted(T,key=lambda t:t["p"])): m=max(m,min(1,t["p"]*(len(T)-k))); t["p_holm"]=m
    for t in T: print(f"{t['a']:9s} vs {t['b']:20s} {t['diff']:+.4f} [{t['ci'][0]:+.4f},{t['ci'][1]:+.4f}] {t['win']}/{t['tie']}/{t['loss']} holm={t['p_holm']:.2g}")
    json.dump(dict(salt=salt,n=1500,dev=[dict(cfg=CF[i],score=float(np.mean(sc[i]))) for i in al],best=best,tests=T,progs=algs),open("results/versus_ff.json","w"),indent=1)
