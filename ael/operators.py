"""Variation: mutation, recombination, targeted repair."""
import copy
from .dsl import *
def _expr_sites(prog): return [(s,i,c) for s in stmts(prog) for i,c in EXPR_SLOTS.get(s[0],[]) if s[i] is not None]
def _subs(e):
    out=[e]
    for a in e[1:]:
        if isinstance(a,list): out+=_subs(a)
    return out
def _set(dst,src): dst[:] = copy.deepcopy(src)
def m_const(r,p):
    cs=[x for s,i,c in _expr_sites(p) for x in _subs(s[i]) if x[0]=="c"]
    if cs: x=r.choice(cs); x[1]=round(x[1]*2**r.gauss(0,.8),4) if x[1] else 1
def m_expr(r,p):
    st=_expr_sites(p)
    if st: s,i,c=r.choice(st); _set(r.choice(_subs(s[i])),rand_expr(r,c,2))
def m_hoist(r,p):
    st=_expr_sites(p)
    if st: s,i,c=r.choice(st); x=r.choice(_subs(s[i])); s[i]=copy.deepcopy(x)
def m_param(r,p):
    if not stmts(p): return   # a previous edit may have emptied the program; typecheck rejects it later
    s=r.choice(stmts(p)); k=s[0]; q=rand_stmt(r,2,[k]) if k not in("IF","REPEAT") else None
    if q and len(s)>1: # copy one field (selector fields travel with their expression)
        i=r.randrange(1,len(s)); s[i]=q[i]
        if k=="REMOVE" and s[1]==2 and s[3] is None: s[3]=rand_expr(r,"seq",2)
        if k=="LSINS" and s[1]==2 and s[5] is None: s[5]=rand_expr(r,"seq",2)
    elif k=="REPEAT": s[1]=r.choice([2,3,4,5,8])
def _blk(r,p):
    b=[b for b,_ in walk_blocks(p)]; return r.choice(b if r.random()<.35 else [p["loop"]])
def m_insert(r,p): b=_blk(r,p); b.insert(r.randint(0,len(b)),rand_stmt(r,1))
def m_delete(r,p):
    b=_blk(r,p)
    if b: b.pop(r.randrange(len(b)))
def m_replace(r,p):
    b=_blk(r,p)
    if b: b[r.randrange(len(b))]=rand_stmt(r,1)
def m_move(r,p):
    b=_blk(r,p)
    if len(b)>1: s=b.pop(r.randrange(len(b))); b.insert(r.randint(0,len(b)),s)
def m_dup(r,p):
    b=_blk(r,p)
    if b: b.insert(r.randint(0,len(b)),copy.deepcopy(r.choice(b)))
def m_wrap(r,p):
    b=_blk(r,p)
    if b:
        i=r.randrange(len(b)); j=r.randint(i+1,len(b)); inner=b[i:j]
        b[i:j]=[["IF",rand_expr(r,"state",2),inner,[]] if r.random()<.5 else ["REPEAT",r.choice([2,3,5]),inner]]
def m_unwrap(r,p):
    for b,_ in walk_blocks(p):
        for i,s in enumerate(b):
            if s[0] in BLOCK_SLOTS: b[i:i+1]=s[BLOCK_SLOTS[s[0]][0]]; return
MUTATIONS={f.__name__[2:]:f for f in (m_const,m_expr,m_hoist,m_param,m_insert,m_delete,m_replace,m_move,m_dup,m_wrap,m_unwrap)}
def mutate(r,prog,weights=None):
    names=list(MUTATIONS); w=[weights[n] for n in names] if weights else [2,2,1,3,2,2,2,1,1,1,.5]
    for _ in range(30):
        p=copy.deepcopy(prog); used=[]
        for _ in range(1+(r.random()<.35)+(r.random()<.1)):
            n=r.choices(names,w)[0]; MUTATIONS[n](r,p); used.append(n)
        if valid(p) and canon(p)!=canon(prog): return p,used
    return rand_program(r),["restart"]
def crossover(r,a,b):
    for _ in range(30):
        p=copy.deepcopy(a); q=copy.deepcopy(b); x=r.random()
        if x<.25: p["init"]=q["init"]; how="init"
        elif x<.6 and p["loop"] and q["loop"]:
            i=r.randint(0,len(p["loop"])); j=r.randint(i,len(p["loop"])); k=r.randrange(len(q["loop"])); l=r.randint(k+1,len(q["loop"]))
            p["loop"][i:j]=q["loop"][k:l]; how="segment"
        elif x<.8:
            A=[s for s in stmts(p)]; k=r.choice(A); B=[s for s in stmts(q) if s[0]==k[0]]
            if not B: continue
            _set(k,r.choice(B)); how="component"
        else:
            A=_expr_sites(p); B=_expr_sites(q)
            if not A: continue
            s,i,c=r.choice(A); B=[(t,j) for t,j,d in B if d==c]
            if not B: continue
            t,j=r.choice(B); s[i]=copy.deepcopy(t[j]); how="expression"
        if valid(p) and canon(p) not in (canon(a),canon(b)): return p,["x-"+how]
    return mutate(r,a)
def repair(prog,cause):
    """Failure-driven, deterministic targeted modification. Returns None if no repair is known."""
    p=copy.deepcopy(prog)
    if cause in("INCOMPLETE","NO_RESULT"):
        if not any(s[0]=="INSERT" for s in p["init"]): p["init"].insert(1 if p["init"][0][0]=="SORT" else 0,["INSERT",0,0,None]); how="add-init-insert"
        else:
            def fix(b):
                for i,s in enumerate(list(b)):
                    if s[0] in BLOCK_SLOTS:
                        for j in BLOCK_SLOTS[s[0]]: fix(s[j])
                i=0
                while i<len(b):
                    if b[i][0]=="ACCEPT" and (i==0 or b[i-1][0] not in("INSERT",)): b.insert(i,["INSERT",0,0,None]); i+=1
                    i+=1
            fix(p["loop"])
            if any(s[0]=="REMOVE" for s in p["init"]) : p["init"].append(["INSERT",0,0,None])
            how="insert-before-accept"
    elif cause=="MISREPORT":
        def fix(b):
            i=0
            while i<len(b):
                if b[i][0] in BLOCK_SLOTS:
                    for j in BLOCK_SLOTS[b[i][0]]: fix(b[i][j])
                if b[i][0]=="SHAKE" and not(i+1<len(b) and b[i+1][0]=="EVAL"): b.insert(i+1,["EVAL"]); i+=1
                i+=1
        fix(p["init"]); fix(p["loop"]); how="eval-after-shake"
    else: return None
    return (p,["repair-"+how]) if valid(p) and canon(p)!=canon(prog) else None
