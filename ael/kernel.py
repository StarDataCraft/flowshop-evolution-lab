import ctypes, pathlib, os, numpy as np
from .dsl import compile_prog
_so=os.environ.get("AEL_SO",str(pathlib.Path(__file__).resolve().parent.parent/"kernel/libpfsp.so"))
L=ctypes.CDLL(_so); _i=ctypes.POINTER(ctypes.c_int32); _d=ctypes.POINTER(ctypes.c_double); _q=ctypes.POINTER(ctypes.c_int64)
L.run_prog.argtypes=[ctypes.c_int]*2+[_i,_i,_d,ctypes.c_uint64,ctypes.c_int64,ctypes.c_double,_i,_q]
L.native_ig.argtypes=[ctypes.c_int]*2+[_i,ctypes.c_int,ctypes.c_double,ctypes.c_uint64,ctypes.c_int64,ctypes.c_double,_i,_q]
L.eval_perm.argtypes=[ctypes.c_int]*2+[_i,_i,ctypes.c_int]; L.eval_perm.restype=ctypes.c_int64
def P(a,t=_i): return a.ctypes.data_as(t)
K_DEFAULT=300
def budget(inst,k=K_DEFAULT): return int(k*inst["n"]**2*inst["m"])
class Compiled:
    def __init__(s,prog):
        c,k=compile_prog(prog); s.code=np.array(c,np.int32); s.k=np.array(k or [0.0],np.float64)
def run(prog,inst,seed,k=K_DEFAULT,tlim=0.0,cells=None):
    c=prog if isinstance(prog,Compiled) else Compiled(prog); n,m=inst["n"],inst["m"]
    perm=np.zeros(n+1,np.int32); out=np.zeros(8,np.int64)
    rc=L.run_prog(n,m,P(inst["p"]),P(c.code),P(c.k,_d),seed,(1<<62) if tlim else (cells or budget(inst,k)),tlim,P(perm),P(out,_q))
    return dict(rc=rc,reported=int(out[0]),perm=perm[:out[1]].copy(),cells=int(out[2]),iters=int(out[3]),ck=[int(x) for x in out[4:7]])
def native_ig(inst,seed,d=4,T=.4,k=K_DEFAULT,tlim=0.0):
    n,m=inst["n"],inst["m"]; perm=np.zeros(n+1,np.int32); out=np.zeros(8,np.int64)
    L.native_ig(n,m,P(inst["p"]),d,T,seed,(1<<62) if tlim else budget(inst,k),tlim,P(perm),P(out,_q))
    return dict(rc=0,reported=int(out[0]),perm=perm[:n].copy(),cells=int(out[2]),iters=int(out[3]))
def makespan(inst,perm):
    a=np.ascontiguousarray(perm,np.int32); return int(L.eval_perm(inst["n"],inst["m"],P(inst["p"]),P(a),len(a)))
