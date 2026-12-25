"""Typed, JSON-serialisable algorithm language ("FlowDSL").

A program is {"init": block, "loop": block}; a block is a list of statements.
State: current sequence (+ self-reported makespan), pool of unscheduled jobs,
incumbent, best. The language is deliberately permissive: programs can forget to
reinsert jobs or can report a stale makespan. The verifier, not the grammar, is
what guarantees correctness.
"""
from __future__ import annotations
import copy, hashlib, json, random

FEATS = {"TOT":1,"SD":2,"SLOPE":3,"FIRST":4,"LAST":5,"MAXP":6,"POSQ":7,"SAVE":8,"POSF":10,"GAPIN":11,
         "SLACK":12,"FSUM":13,"FF":14,"FFK":15,"DELTA":20,"GAPB":21,"PROG":22,"STAG":23,"NN":24,"MM":25,"RND":30,"LNR":31}
OPS = {"+":(40,2),"-":(41,2),"*":(42,2),"/":(43,2),"min":(44,2),"max":(45,2),"neg":(46,1),"abs":(47,1),"gt":(48,2)}
CTX = {  # expression type -> admissible terminals
 "pool":["TOT","SD","SLOPE","FIRST","LAST","MAXP","RND"],
 "seq":["TOT","SD","SLOPE","FIRST","LAST","MAXP","POSQ","SAVE","SAVE","RND","RND"],
 "tie":["POSF","GAPIN","SLACK","FSUM","GAPIN","SLACK","RND","TOT"],
 "state":["DELTA","GAPB","PROG","STAG","NN","MM","RND","LNR"]}
MAX_NODES, MAX_STMTS, MAX_DEPTH = 13, 16, 3
CONSTS = [0.1,0.25,0.5,1,2,3,4,5,8,10,25]

# ---------- expressions: ["c",x] | [FEAT] | [op,a,b?] ----------
def esize(e): return 1 + sum(esize(a) for a in e[1:] if isinstance(a, list))
def rand_expr(r, ctx, depth=2):
    if depth <= 0 or r.random() < .35:
        if r.random() < .25: return ["c", r.choice(CONSTS)]
        return [r.choice(CTX[ctx])]
    op = r.choice(list(OPS))
    return [op] + [rand_expr(r, ctx, depth-1) for _ in range(OPS[op][1])]
def rand_d(r):
    x = r.random()
    if x < .7: return ["c", r.choice([1,2,3,4,5,6,8])]
    if x < .85: return ["+", ["c", r.choice([1,2,3])], ["*", ["c", r.choice([1,2,4,6])], [r.choice(["RND","STAG","NN","PROG"])]]]
    return rand_expr(r, "state", 2)
def rand_accept(r):
    x = r.random()
    if x < .3: return ["c", -1]                                    # improvements/equal only
    if x < .65: return ["-", ["neg",["LNR"]], ["*",["DELTA"],["c",r.choice([5,10,15,25,50,100])]]]  # Metropolis
    return rand_expr(r, "state", 3)

# ---------- statements ----------
def tie(r): return None if r.random() < .45 else rand_expr(r, "tie", 2)
def rand_stmt(r, depth=0, kinds=None):
    k = kinds or ["SORT","INSERT","INSERT","REMOVE","REMOVE","LSINS","LSINS","LSSWAP","SHAKE","EVAL","ACCEPT","ACCEPT","RESTART"] + (["IF","REPEAT"] if depth < 2 else [])
    k = r.choice(k)
    if k == "SORT": return [k, rand_expr(r, "pool", 2)]
    if k == "INSERT": return [k, r.choice([0,0,0,.1,.3]), r.choice([0,0,0,1,2]), tie(r)]
    if k == "REMOVE":
        s = r.choice([0,0,1,2]); return [k, s, rand_d(r), rand_expr(r,"seq",2) if s == 2 else None]
    if k == "LSINS":
        o = r.choice([0,0,1,2]); return [k, o, r.choice([0,0,1,2]), r.choice([0,1]), tie(r), rand_expr(r,"seq",2) if o == 2 else None]
    if k == "LSSWAP": return [k, r.choice([0,1]), r.choice([0,1])]
    if k == "SHAKE": return [k, r.choice([1,2,3,5])]
    if k == "ACCEPT": return [k, rand_accept(r)]
    if k == "IF": return [k, rand_expr(r,"state",2), [rand_stmt(r,depth+1)], [rand_stmt(r,depth+1)] if r.random()<.5 else []]
    if k == "REPEAT": return [k, r.choice([2,3,5]), [rand_stmt(r,depth+1) for _ in range(r.choice([1,2]))]]
    return [k]
def rand_program(r):
    while True:
        p = _rand_program(r)
        if valid(p): return p
def _rand_program(r):
    init = [["SORT", rand_expr(r,"pool",2)], rand_stmt(r, kinds=["INSERT"])] if r.random() < .8 else [rand_stmt(r) for _ in range(r.randint(1,3))]
    if r.random() < .3: init.append(rand_stmt(r, kinds=["LSINS","LSSWAP"]))
    return {"init": init, "loop": [rand_stmt(r) for _ in range(r.randint(1,7))]}

# child slots of each statement: (index, type)
EXPR_SLOTS = {"SORT":[(1,"pool")],"INSERT":[(3,"tie")],"REMOVE":[(2,"state"),(3,"seq")],"LSINS":[(4,"tie"),(5,"seq")],"ACCEPT":[(1,"state")],"IF":[(1,"state")]}
BLOCK_SLOTS = {"IF":[2,3],"REPEAT":[2]}
def walk_blocks(prog):
    out = []
    def go(b, d):
        out.append((b, d))
        for s in b:
            for i in BLOCK_SLOTS.get(s[0], []): go(s[i], d+1)
    go(prog["init"],0); go(prog["loop"],0); return out
def stmts(prog): return [s for b,_ in walk_blocks(prog) for s in b]
def complexity(prog):
    return sum(1 + sum(esize(s[i]) for i,_ in EXPR_SLOTS.get(s[0],[]) if s[i] is not None) for s in stmts(prog))

class TypeError_(ValueError): pass
def check_expr(e, ctx):
    if e[0] == "c":
        if not isinstance(e[1], (int,float)) or abs(e[1]) > 1e6: raise TypeError_("const")
    elif e[0] in OPS:
        if len(e)-1 != OPS[e[0]][1]: raise TypeError_("arity")
        for a in e[1:]: check_expr(a, ctx)
    elif e[0] not in CTX[ctx] and not (ctx=="tie" and e[0] in ("FF","FFK")):  # literature rule: usable, never sampled by the search
         raise TypeError_(f"{e[0]} not allowed in {ctx}")
def typecheck(prog):
    n = 0
    for b,d in walk_blocks(prog):
        if d > MAX_DEPTH: raise TypeError_("depth")
        for s in b:
            n += 1
            for i,ctx in EXPR_SLOTS.get(s[0],[]):
                if s[i] is None:
                    if ctx in ("tie","seq"): continue
                    raise TypeError_("missing expr")
                if esize(s[i]) > MAX_NODES: raise TypeError_("expr too large")
                check_expr(s[i], ctx)
            if s[0]=="REMOVE" and s[1]==2 and s[3] is None: raise TypeError_("selector")
            if s[0]=="LSINS" and s[1]==2 and s[5] is None: raise TypeError_("selector")
    if n > MAX_STMTS or not prog["init"]: raise TypeError_("size")
def valid(prog):
    try: typecheck(prog); return True
    except TypeError_: return False

# ---------- compile to integer bytecode ----------
def compile_prog(prog):
    typecheck(prog); K = []
    def ex(e):
        out = []
        def go(e):
            if e[0]=="c": out.extend([100,len(K)]); K.append(float(e[1]))
            elif e[0] in OPS:
                for a in e[1:]: go(a)
                out.append(OPS[e[0]][0])
            else: out.append(FEATS[e[0]])
        if e is not None: go(e)
        return [len(out)] + out
    def bl(b):
        out = [len(b)]
        for s in b: c = st(s); out += [len(c)] + c
        return out
    def st(s):
        k = s[0]
        if k=="SORT": return [1]+ex(s[1])
        if k=="INSERT": return [2,int(round(s[1]*100)),s[2]]+ex(s[3])
        if k=="REMOVE": return [3,s[1]]+ex(s[2])+ex(s[3])
        if k=="LSINS": return [4,s[1],s[2],s[3]]+ex(s[4])+ex(s[5])
        if k=="LSSWAP": return [5,s[1],s[2]]
        if k=="SHAKE": return [6,s[1]]
        if k=="EVAL": return [7]
        if k=="ACCEPT": return [8]+ex(s[1])
        if k=="IF": a,b = bl(s[2]),bl(s[3]); return [9]+ex(s[1])+[len(a)]+a+[len(b)]+b
        if k=="REPEAT": a = bl(s[2]); return [10,s[1],len(a)]+a
        if k=="RESTART": return [11]
        raise TypeError_(k)
    a,b = bl(prog["init"]),bl(prog["loop"])
    return [len(a)]+a+[len(b)]+b, K

def canon(prog): return json.dumps(prog, separators=(",",":"), sort_keys=True)
def pid(prog): return hashlib.sha256(canon(prog).encode()).hexdigest()[:12]

def family(prog):
    """Structural family: which mechanisms the main loop uses (diversity descriptor)."""
    L = [s for s in stmts({"init":[],"loop":prog["loop"]})]
    rm = "".join(sorted({"rbs"[s[1]] for s in L if s[0]=="REMOVE"})) or "-"
    ls = ("i" if any(s[0]=="LSINS" for s in L) else "")+("w" if any(s[0]=="LSSWAP" for s in L) else "") or "-"
    part = "-"; seen = False
    for s in L:
        if s[0]=="REMOVE": seen = True
        elif s[0]=="INSERT": seen = False
        elif s[0] in ("LSINS","LSSWAP") and seen: part = "p"
    t = "t" if any(s[0] in("INSERT","LSINS") and s[-1 if s[0]=="INSERT" else 4] is not None for s in L) else "-"
    ctl = "c" if any(s[0] in("IF","REPEAT","RESTART") for s in L) else "-"
    return f"{rm}|{ls}|{part}|{t}|{ctl}"

# ---------- pretty printer ----------
def show_e(e):
    if e is None: return "first"
    if e[0]=="c": return f"{e[1]:g}"
    if e[0] in ("min","max","neg","abs","gt"): return f"{e[0]}({', '.join(show_e(a) for a in e[1:])})"
    if e[0] in OPS: return f"({show_e(e[1])} {e[0]} {show_e(e[2])})"
    return e[0]
def pretty(prog):
    out = []
    def go(b, d):
        for s in b:
            p = "  "*d; k = s[0]
            if k=="SORT": out.append(f"{p}sort pool by descending {show_e(s[1])}")
            elif k=="INSERT": out.append(f"{p}insert pool jobs at best position, tie={show_e(s[3])}"+(f", soft weight {s[1]}" if s[1] and s[3] else "")+(f", re-optimise ±{s[2]} neighbours" if s[2] else ""))
            elif k=="REMOVE": out.append(f"{p}remove d={show_e(s[2])} jobs: "+["at random","as one random block",f"highest {show_e(s[3])}"][s[1]])
            elif k=="LSINS": out.append(f"{p}insertion local search, order="+["random","sequence",f"descending {show_e(s[5])}"][s[1]]+f", passes={s[2] or 'until local optimum'}, {'accept equal' if s[3] else 'strict'}, tie={show_e(s[4])}")
            elif k=="LSSWAP": out.append(f"{p}adjacent-swap local search, passes={s[1] or 'until local optimum'}, {'accept equal' if s[2] else 'strict'}")
            elif k=="SHAKE": out.append(f"{p}swap {s[1]} random pairs (makespan becomes stale)")
            elif k=="EVAL": out.append(f"{p}re-evaluate makespan")
            elif k=="ACCEPT": out.append(f"{p}record best; keep if not worse or {show_e(s[1])} > 0, else revert")
            elif k=="IF":
                out.append(f"{p}if {show_e(s[1])} > 0:"); go(s[2],d+1) if s[2] else out.append(p+"  pass")
                if s[3]: out.append(f"{p}else:"); go(s[3],d+1)
            elif k=="REPEAT": out.append(f"{p}repeat {s[1]} times:"); go(s[2],d+1) if s[2] else out.append(p+"  pass")
            elif k=="RESTART": out.append(f"{p}restart from best")
    out.append("init:"); go(prog["init"],1); out.append("loop until budget:"); go(prog["loop"],1)
    return "\n".join(out)
