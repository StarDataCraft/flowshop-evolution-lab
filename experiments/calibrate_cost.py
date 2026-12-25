"""Is the cell model a fair proxy for time? ns/cell over random programs and baselines."""
import random,time,json,numpy as np
from ael import dsl,kernel
from ael.instances import gen,mk
from ael.baselines import BASE
X=[mk("c","c",gen("uniform",n,m,np.random.default_rng(1))) for n,m in((20,10),(50,10),(50,20))]
def rate(p):
    t=c=0
    for x in X:
        a=time.perf_counter(); q=kernel.run(p,x,1); t+=time.perf_counter()-a; c+=q["cells"]
    return 1e9*t/c if c>1e6 else None
r=random.Random(9); v=[]; 
for _ in range(250):
    p=dsl.rand_program(r); 
    if p["loop"]: v.append((rate(p),dsl.canon(p)))
v=[x for x in v if x[0]]; a=np.array([x[0] for x in v]); b={k:rate(p) for k,p in BASE.items() if p["loop"]}
out=dict(random_ns_per_cell={q:float(np.quantile(a,float(q))) for q in("0","0.05","0.5","0.95","1")},baselines=b,slowest=sorted(v)[-3:]); json.dump(out,open("results/cost_calibration.json","w"),indent=1); print(json.dumps(out,indent=1))
