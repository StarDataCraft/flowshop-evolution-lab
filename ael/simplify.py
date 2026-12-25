"""Ablation-driven simplification: drop any statement / expression that is not pulling its weight on development data."""
import copy,numpy as np
from . import dsl,kernel,verify
def variants(p):
    out=[]
    for bi,(b,_) in enumerate(dsl.walk_blocks(p)):
        for i,s in enumerate(b):
            q=copy.deepcopy(p); bb=dsl.walk_blocks(q)[bi][0]; bb.pop(i); out.append((f"drop {s[0]}",q))
            if s[0] in dsl.BLOCK_SLOTS: q=copy.deepcopy(p); bb=dsl.walk_blocks(q)[bi][0]; bb[i:i+1]=bb[i][dsl.BLOCK_SLOTS[s[0]][0]]; out.append((f"unwrap {s[0]}",q))
            for j,ctx in dsl.EXPR_SLOTS.get(s[0],[]):
                if s[j] is None: continue
                if ctx=="tie": q=copy.deepcopy(p); dsl.walk_blocks(q)[bi][0][i][j]=None; out.append((f"{s[0]} tie->first",q))
                for a in s[j][1:]:
                    if isinstance(a,list): q=copy.deepcopy(p); dsl.walk_blocks(q)[bi][0][i][j]=copy.deepcopy(a); out.append((f"{s[0]} expr->{dsl.show_e(a)}",q))
            if s[0]=="INSERT" and s[2]: q=copy.deepcopy(p); dsl.walk_blocks(q)[bi][0][i][2]=0; out.append(("INSERT reopt->0",q))
            if s[0]=="INSERT" and s[1]: q=copy.deepcopy(p); dsl.walk_blocks(q)[bi][0][i][1]=0; out.append(("INSERT soft->0",q))
            if s[0]=="LSINS" and s[3]: q=copy.deepcopy(p); dsl.walk_blocks(q)[bi][0][i][3]=0; out.append(("LSINS neutral->strict",q))
            if s[0]=="LSINS" and s[1]: q=copy.deepcopy(p); t=dsl.walk_blocks(q)[bi][0][i]; t[1]=0; t[5]=None; out.append(("LSINS order->random",q))
            if s[0]=="REMOVE" and s[1]: q=copy.deepcopy(p); t=dsl.walk_blocks(q)[bi][0][i]; t[1]=0; t[3]=None; out.append(("REMOVE selector->random",q))
    seen=set(); return [(n,q) for n,q in out if dsl.valid(q) and dsl.canon(q)!=dsl.canon(p) and not(dsl.canon(q) in seen or seen.add(dsl.canon(q)))]
def ablate(P,p,blocks=range(100,106)):
    base=np.stack([P.block(kernel.Compiled(p),b) for b in blocks]).mean(0); out=[]
    for n,q in variants(p):
        if not verify.gate(q)["ok"]: out.append(dict(name=n,fail=True)); continue
        try: v=np.stack([P.block(kernel.Compiled(q),b) for b in blocks]).mean(0)
        except ValueError: out.append(dict(name=n,fail=True)); continue
        d=v-base; out.append(dict(name=n,delta=float(d.mean()),se=float(d.std(ddof=1)/np.sqrt(len(d))),cx=dsl.complexity(q),prog=q))
    return float(base.mean()),out
def simplify(P,p,tol=.003,log=print):
    while True:
        base,A=ablate(P,p); ok=[a for a in A if not a.get("fail") and a["delta"]<=tol and a["cx"]<=dsl.complexity(p)]
        if not ok: return p,base,A
        a=min(ok,key=lambda a:(a["delta"]*20+a["cx"]*.01)); log(f"  {a['name']}: {a['delta']:+.4f} cx {dsl.complexity(p)}->{a['cx']}"); p=a["prog"]
