"""Fair human baseline: exhaustively tune the classic IG design space on the SAME development data used by evolution."""
import json,itertools,numpy as np
from ael import kernel,dsl
from ael.discover import Pool
from ael.baselines import ig,FF
from ael.sandbox import pmap
def cfgs():
    for d,T,pa,tie,neu in itertools.product([1,2,3,4,6,8,11,15],[.1,.2,.4,.7,1.0],[0,1],[None,FF,["neg",["SLACK"]]],[0,1]):
        p=ig(d,T,bool(pa),tie)
        for s in dsl.stmts(p):
            if s[0]=="LSINS": s[3]=neu
        yield dict(d=d,T=T,partial=pa,tie=dsl.show_e(tie),neutral=neu),p
def measure(ids,b0,b1):
    P=Pool(300); A=list(cfgs()); return {i:[float(P.block(kernel.Compiled(A[i][1]),b).mean()) for b in range(b0,b1)] for i in ids}
if __name__=="__main__":
    A=list(cfgs()); sc={i:[] for i in range(len(A))}; alive=list(sc); spent=0
    for b0,b1,keep in((0,1,160),(1,3,50),(3,8,14),(8,20,8)):
        got={}
        def f(k,s,v): assert s=="ok",v; got.update(v)
        pmap([(j,measure,(alive[j::2],b0,b1),{}) for j in(0,1)],on_result=f); spent+=len(alive)*(b1-b0)*60
        for i in alive: sc[i]+=got[i]
        alive=sorted(alive,key=lambda i:np.mean(sc[i]))[:keep]; print(b1,A[alive[0]][0],np.mean(sc[alive[0]]),flush=True)
    json.dump(dict(spent=spent,configs=len(A),top=[dict(cfg=A[i][0],dev=float(np.mean(sc[i])),prog=A[i][1]) for i in alive]),open("results/tuned_baseline.json","w"),indent=1)
    for i in alive: print(A[i][0],round(np.mean(sc[i]),4))
