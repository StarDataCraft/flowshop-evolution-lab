"""Command-line laboratory.  python3 -m ael.cli <command> --help"""
import argparse,json,sqlite3,numpy as np
from . import dsl,kernel,verify
from .baselines import BASE
DB="results/lab.sqlite"
def load(key):
    if key in BASE: return BASE[key]
    F=json.load(open("results/frozen.json")); al={"evolved":F["champion"]["prog"],"evolved-simplified":F["simplified"]["prog"],"tuned":F["tuned"]["prog"]}
    if key in al: return al[key]
    r=sqlite3.connect(DB).execute("select prog from candidates where pid like ? limit 1",(key+"%",)).fetchone()
    if not r: raise SystemExit("unknown algorithm "+key)
    return json.loads(r[0])
def arena(a):
    from .instances import gen,mk
    ps={k:kernel.Compiled(load(k)) for k in a.algos}; V={k:[] for k in ps}
    for i in range(a.count):
        x=mk("x","x",gen(a.kind,a.n,a.m,np.random.default_rng([a.seed,i])))
        for k,c in ps.items(): V[k].append(np.mean([verify.check(x,kernel.run(c,x,s,k=a.budget))[1] for s in range(5)]))
    b=np.array(V[a.algos[0]]); print(f"{a.count} {a.kind} {a.n}x{a.m} instances, 5 seeds; % makespan vs {a.algos[0]}")
    for k in ps: d=100*(np.array(V[k])/b-1); print(f"  {k:22s} {d.mean():+.3f} ± {1.96*d.std(ddof=1)/len(d)**.5:.3f}  W/T/L {(d<0).sum()}/{(d==0).sum()}/{(d>0).sum()}")
def show(a): p=load(a.algo); print(dsl.pretty(p)); print("family",dsl.family(p),"complexity",dsl.complexity(p),"gate",verify.gate(p))
def deep(a): print(json.dumps(verify.deep_verify(load(a.algo),a.trials),indent=1))
def lineage(a):
    c=sqlite3.connect(DB); i=a.algo; seen=set()
    while i and i not in seen:
        seen.add(i); r=c.execute("select run_id,idx,parent1,parent2,ops,status,fitness,complexity,family from candidates where pid=? and run_id like ? order by idx limit 1",(i,a.run)).fetchone()
        if not r: break
        print(f"{i} {r[0]}#{r[1]} {r[4]:28s} {r[5]:14s} fit={r[6] if r[6] is None else round(r[6],4)} cx={r[7]} {r[8]} x {r[3] or '-'}"); i=r[2]
def query(a):
    c=sqlite3.connect(DB)
    for r in c.execute("select run_id,pid,status,fitness,complexity,family,ops from candidates where (? is null or status like ?) and (? is null or family like ?) and (? is null or run_id like ?) order by fitness is null,fitness limit ?",(a.status,a.status,a.family,a.family,a.run,a.run,a.limit)): print(*r)
def failures(a):
    c=sqlite3.connect(DB)
    for cause,n in c.execute("select cause,count(*) from failures group by 1"): print(cause,n)
    for i,cause in c.execute("select pid,cause from failures where cause=? limit ?",(a.cause,a.limit)).fetchall(): p=load(i); print("\n"+i,cause,"minimal input:",verify.minimize(p,cause)); print(dsl.pretty(p))
def evolve(a):
    from .search import run_search
    from .store import save_run
    r=run_search(a.strategy,a.seed,a.budget,f"cli-{a.strategy}-{a.seed}","cli"); save_run(DB,r); print("best",r["final"][0][1],"candidates",len(r["rows"])); print(dsl.pretty(r["final"][0][0]))
def main():
    P=argparse.ArgumentParser(); S=P.add_subparsers(required=True)
    q=S.add_parser("arena"); q.add_argument("algos",nargs="+"); q.add_argument("--kind",default="uniform"); q.add_argument("-n",type=int,default=50); q.add_argument("-m",type=int,default=10); q.add_argument("--count",type=int,default=40); q.add_argument("--seed",type=int,default=1); q.add_argument("--budget",type=int,default=300); q.set_defaults(f=arena)
    q=S.add_parser("show"); q.add_argument("algo"); q.set_defaults(f=show)
    q=S.add_parser("verify"); q.add_argument("algo"); q.add_argument("--trials",type=int,default=100); q.set_defaults(f=deep)
    q=S.add_parser("lineage"); q.add_argument("algo"); q.add_argument("--run",default="%"); q.set_defaults(f=lineage)
    q=S.add_parser("query"); q.add_argument("--status"); q.add_argument("--family"); q.add_argument("--run"); q.add_argument("--limit",type=int,default=20); q.set_defaults(f=query)
    q=S.add_parser("failures"); q.add_argument("--cause",default="MISREPORT"); q.add_argument("--limit",type=int,default=3); q.set_defaults(f=failures)
    q=S.add_parser("evolve"); q.add_argument("--strategy",default="ga"); q.add_argument("--seed",type=int,default=0); q.add_argument("--budget",type=int,default=24000); q.set_defaults(f=evolve)
    a=P.parse_args(); a.f(a)
if __name__=="__main__": main()
