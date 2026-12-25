"""Collects the numbers the lab page shows. Everything is read from results/, nothing typed by hand."""
import json,sqlite3
from ael import dsl,verify
from ael.baselines import BASE
J=lambda n:json.load(open(f"results/{n}.json")); c=sqlite3.connect("results/lab.sqlite"); F=J("frozen")
short=lambda p:dsl.pretty(p)
algos={"evolved":F["champion"]["prog"],"evolved-simplified":F["simplified"]["prog"],"tuned IG":F["tuned"]["prog"],**BASE}
cols="pid,parent1,parent2,ops,status,fitness,complexity,family,prog,run_id,idx"
def rows(q,*a): return [dict(zip(cols.split(","),r)) for r in c.execute(f"select {cols} from candidates where {q}",a)]
def slim(r): r["code"]=short(json.loads(r.pop("prog"))); r["fitness"]=None if r["fitness"] is None else round(r["fitness"],4); return r
line=[];i="a17794ac5d08"
while i:
    r=rows("pid=? and run_id='discovery2-1' order by idx limit 1",i)
    if not r: break
    line.append(slim(r[0])); i=line[-1]["parent1"]
cand=[slim(r) for r in rows("run_id like 'discovery2%' and status='ok' order by fitness limit 160")]
for st in("rejected:INCOMPLETE","rejected:MISREPORT","raced-out","clone"): cand+=[slim(r) for r in rows("run_id like 'discovery2%' and status=? order by idx desc limit 35",st)]
cex=[]
for cause in("MISREPORT","INCOMPLETE","NO_RESULT"):
    got=[]
    for pid,run in c.execute("select pid,run_id from failures where cause=? and run_id like 'discovery2%' limit 60",(cause,)).fetchall():
        p=json.loads(c.execute("select prog from candidates where pid=?",(pid,)).fetchone()[0]); m=verify.minimize(p,cause)
        if m: got.append((dsl.complexity(p),dict(pid=pid,run=run,cause=cause,min=m,code=short(p))))
    cex+=[g for _,g in sorted(got,key=lambda t:t[0])[:4]]
late=c.execute("select pid,run_id,detail from failures where cause like 'LATE%'").fetchall()
par=J("pareto"); pts=[{k:(round(x[k],4) if isinstance(x[k],float) else x[k]) for k in("id","q","fast","worst","cx","work","front")}|{"code":short(x["prog"])} for x in par["points"]]
cnt=dict(candidates=c.execute("select count(*) from candidates").fetchone()[0],runs=c.execute("select count(*) from runs").fetchone()[0],fail=dict(c.execute("select cause,count(*) from failures group by 1").fetchall()),status=dict(c.execute("select case when status like 'rejected%' then 'rejected' else status end s,count(*) from candidates group by s").fetchall()))
ch=J("challenge"); S=J("strategies_summary")
for a in S["arms"].values(): a.pop("curve",None)
json.dump(dict(algos={k:dict(p=p,code=short(p),cx=dsl.complexity(p)) for k,p in algos.items()},hidden=J("hidden_summary"),confirm=J("confirm"),strategies=S,noise=J("noise_summary"),
    budgets=[ch[f"budget{k}"] for k in(30,100,300,1000,3000)],wall=ch["wall"],timing=ch["timing"],ablation=ch["ablation"],attacks={k:{q:v[q] for q in("start","found","fresh")} for k,v in ch.items() if k.startswith("attack")},
    pareto=pts,survival=par["survival"],rho=par["rho"],line=line,cand=cand,cex=cex,late=late,counts=cnt,mechanism=J("mechanism"),frozen={k:F[k] for k in("sha256","frozen_at")},verify=F["champion"]["verify"]),open("lab/lab.json","w"),separators=(",",":"))
print(len(line),len(cand),len(cex),len(pts),cnt)
