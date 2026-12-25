import random, json, subprocess, sys, numpy as np, pytest
from hypothesis import given, settings, strategies as st
from ael import dsl, kernel, reference as R, verify, operators as O
from ael.baselines import BASE
from ael.instances import gen, mk, taillard_set, dev, val
def inst(n,m,s,k="uniform"): return mk("t","t",gen(k,n,m,np.random.default_rng(s)))
prog=st.integers(0,2**31).map(lambda s:dsl.rand_program(random.Random(s)))
mat=st.integers(1,7).flatmap(lambda n:st.integers(1,5).flatmap(lambda m:st.lists(st.lists(st.integers(0,60),min_size=m,max_size=m),min_size=n,max_size=n)))
# --- unit / boundary
def test_hand_makespan():
    x=mk("h","h",np.array([[3,2],[1,4]],np.int32)); assert kernel.makespan(x,[0,1])==9; assert kernel.makespan(x,[1,0])==7
def test_taillard_first_instance():  # generator checked against the published bound structure
    t=taillard_set(); assert len(t)==110; assert t[0]["p"][0,0]==54 and t[0]["p"].min()>=1 and t[0]["p"].max()<=99
def test_never_below_published_optimum():
    for x in taillard_set(20): assert kernel.makespan(x,kernel.run(BASE["IG_ALL (2017)"],x,1)["perm"])>=x["ref"]
@pytest.mark.parametrize("name",BASE)
def test_baselines_pass_gate(name): assert verify.gate(BASE[name])["ok"]
def test_dev_val_disjoint(): assert not {x["p"].tobytes() for x in dev()}&{x["p"].tobytes() for x in val()}
# --- evaluator properties and metamorphic relations
@given(mat,st.randoms())
def test_evaluators_agree(p,r):
    q=list(range(len(p))); r.shuffle(q); x=mk("h","h",np.array(p,np.int32)); assert kernel.makespan(x,q)==R.makespan(p,q)
@given(mat,st.randoms())
def test_reversibility(p,r):
    q=list(range(len(p))); r.shuffle(q); assert R.makespan(p,q)==R.makespan([row[::-1] for row in p],q[::-1])
@given(mat,st.integers(1,9))
def test_scaling(p,k): q=list(range(len(p))); assert R.makespan([[k*x for x in r] for r in p],q)==k*R.makespan(p,q)
@given(mat)
def test_monotone_and_bound(p):
    q=list(range(len(p))); c=R.makespan(p,q); assert c>=R.lower_bound(p); p2=[list(r) for r in p]; p2[0][0]+=5; assert R.makespan(p2,q)>=c
# --- differential: C interpreter vs independent Python interpreter on random programs
@settings(max_examples=400,deadline=None)
@given(prog,st.integers(1,9),st.integers(1,6),st.integers(0,2**20),st.sampled_from(["uniform","sparse","bimodal","lowvar"]))
def test_differential(p,n,m,s,k):
    x=inst(n,m,s,k); B=25*n*n*m+100; a=kernel.run(p,x,s,cells=B); b,v,c=R.Ref(p,x["p"],s,B).run()
    assert a["cells"]==c and a["reported"]==v and a["perm"].tolist()==(b or [])
@settings(max_examples=30,deadline=None)
@given(st.integers(0,10**6))
def test_native_ig_feasible(s):
    x=inst(1+s%15,1+s%7,s); r=kernel.native_ig(x,s); assert verify.check(x,r)[0] is None
# --- the gate must catch planted bugs
def test_gate_catches_cheats():
    neh=BASE["NEH"]["init"]
    assert verify.gate({"init":[["SORT",["TOT"]]],"loop":[]})["cause"]=="INCOMPLETE"
    assert verify.gate({"init":neh,"loop":[["REMOVE",0,["c",2],None],["EVAL"],["ACCEPT",["c",1]]]})["cause"]=="INCOMPLETE"
    assert verify.gate({"init":neh,"loop":[["LSINS",0,1,1,None,None],["SHAKE",2],["ACCEPT",["c",1]]]})["cause"]=="MISREPORT"
def test_repair_and_minimize():
    bad={"init":BASE["NEH"]["init"],"loop":[["REMOVE",0,["c",2],None],["EVAL"],["ACCEPT",["c",1]]]}
    m=verify.minimize(bad,"INCOMPLETE"); assert m and len(m["p"])<=2
    assert verify.gate(O.repair(bad,"INCOMPLETE")[0])["ok"]
# --- representation
@settings(max_examples=300,deadline=None)
@given(prog,prog,st.integers(0,2**31))
def test_variation_closed_and_roundtrip(a,b,s):
    r=random.Random(s)
    for c in(O.mutate(r,a)[0],O.crossover(r,a,b)[0]):
        dsl.typecheck(c); assert dsl.pid(json.loads(dsl.canon(c)))==dsl.pid(c); dsl.pretty(c); dsl.family(c)
def test_type_errors():
    with pytest.raises(ValueError): dsl.typecheck({"init":[["SORT",["DELTA"]]],"loop":[]})

def test_mutating_tiny_programs_never_crashes():  # regression: double delete emptied a one-statement program
    r=random.Random(0); p={"init":[["INSERT",0,0,None]],"loop":[]}
    for _ in range(3000): O.mutate(r,p); O.crossover(r,p,p)

@settings(max_examples=150,deadline=None)
@given(st.integers(1,9),st.integers(1,6),st.integers(0,2**20),st.sampled_from(["FF","FFK"]),st.integers(0,1),st.booleans())
def test_literature_tie_rule_differential(n,m,s,rule,neu,part):
    from ael.baselines import ig
    p=ig(2,.7,part,[rule])
    for q in dsl.stmts(p):
        if q[0]=="LSINS": q[3]=neu
    x=inst(n,m,s); B=40*n*n*m+100; a=kernel.run(p,x,s,cells=B); b,v,c=R.Ref(p,x["p"],s,B).run()
    assert (a["cells"],a["reported"],a["perm"].tolist())==(c,v,b)
