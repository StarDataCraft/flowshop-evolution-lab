"""Did evolution rediscover the slack rule without being shown it? And are runs bit-reproducible?"""
import json,sqlite3
from ael import dsl
from ael.search import run_search
def coef(e,sign=1):
    """Signs with which SLACK enters an additive expression."""
    if e is None or e[0]=="c": return set()
    if e[0]=="SLACK": return {sign}
    if e[0] in("+","min","max"): return coef(e[1],sign)|coef(e[2],sign)
    if e[0]=="-": return coef(e[1],sign)|coef(e[2],-sign)
    if e[0]=="neg": return coef(e[1],-sign)
    if e[0]=="*" and e[1][0]=="c": return coef(e[2],sign*(1 if e[1][1]>0 else -1))
    if e[0]=="*" and e[2][0]=="c": return coef(e[1],sign*(1 if e[2][1]>0 else -1))
    if e[0]=="/" and e[2][0]=="c": return coef(e[1],sign*(1 if e[2][1]>0 else -1))
    return set()
def rule(p):
    L=[s for s in dsl.stmts({"init":[],"loop":p["loop"]}) if s[0]=="LSINS"]; return dict(neutral=any(s[3] for s in L),slack=any(-1 in coef(s[4]) for s in L),both=any(s[3] and -1 in coef(s[4]) for s in L))
out={}
N=json.load(open("results/noise.json"))
for a in("random-fixed","ga-fixed","random-fresh","evolve-fresh"): out[a]=[rule(q["champion"]) for q in N if q["arm"]==a]
D=json.load(open("results/discovery.json")); out["round2 from published only"]=[rule(D[k]["final"][0][0]) for k in "01"]
S=json.load(open("results/strategies.json"))
for a in("random","mutation","ga","guided","islands","mapelites","nsga"): out["short:"+a]=[rule(q["champion"]) for q in S if q["arm"]==a]
T={k:dict(n=len(v),neutral=sum(x["neutral"] for x in v),slack=sum(x["slack"] for x in v),both=sum(x["both"] for x in v)) for k,v in out.items()}
for k,v in T.items(): print(k,v)
import random; r=random.Random(1); B=[rule(dsl.rand_program(r)) for _ in range(20000)]; T["random program base rate"]=dict(n=20000,both=sum(x["both"] for x in B)); print("base rate",T["random program base rate"])
a=run_search("ga",0,24000,"replay"); c=sqlite3.connect("results/lab.sqlite"); old=c.execute("select pid,status,fitness from candidates where run_id='ga-0' order by idx").fetchall(); new=[(q[2],q[7],q[8]) for q in a["rows"]]
T["replay"]=dict(run="ga-0",candidates=len(new),identical=new==old); print(T["replay"])
print(c.execute("select experiment,count(*) from runs group by 1").fetchall(),c.execute("select count(*) from candidates").fetchone(),c.execute("select count(distinct pid) from candidates").fetchone(),c.execute("select cause,count(*) from failures group by 1").fetchall(),c.execute("select status,count(*) from candidates where run_id like 'discovery2%' group by 1").fetchall())
json.dump(T,open("results/mechanism.json","w"),indent=1)
