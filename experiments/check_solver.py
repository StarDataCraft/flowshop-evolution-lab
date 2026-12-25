"""Does the packaged solver reproduce the laboratory algorithm? Same instances, same seconds."""
import json,sys,numpy as np
sys.path.insert(0,"solver/src")
import flowshop_solver as fs
from ael import kernel
from ael.instances import taillard_set
V=json.load(open("results/versus_ff.json"))["progs"]; T=[x for x in taillard_set(100)][::3]; R={"solver":[],"kernel":[],"IG_ALL":[]}
print("engine","c" if fs._core else "python")
for i,x in enumerate(T):
    s=.02; g=lambda v:100*(v/x["ref"]-1)
    R["solver"].append(g(np.mean([fs.solve(x["p"].tolist(),s,q).makespan for q in range(5)]))); R["kernel"].append(g(np.mean([kernel.run(V["minimal"],x,q,tlim=s)["reported"] for q in range(5)]))); R["IG_ALL"].append(g(np.mean([kernel.run(V["IG_ALL (2017)"],x,q,tlim=s)["reported"] for q in range(5)])))
print({k:round(float(np.mean(v)),3) for k,v in R.items()},"gap %, 20 ms each,",len(T),"Taillard instances")
