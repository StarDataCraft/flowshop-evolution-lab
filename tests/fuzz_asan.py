"""Memory-safety fuzz: random programs on random instances under ASAN/UBSAN."""
import random, numpy as np
from ael import dsl, kernel, operators as O
from ael.instances import gen, mk
r=random.Random(3); g=np.random.default_rng(3)
for t in range(6000):
    p=dsl.rand_program(r)
    if t%2: p=O.mutate(r,p)[0]
    n,m=int(g.integers(1,25)),int(g.integers(1,9)); kernel.run(p,mk("f","f",gen("uniform",n,m,g)),t,cells=20*n*n*m+50)
    if t%50==0: kernel.native_ig(mk("f","f",gen("uniform",n,m,g)),t,k=20)
print("fuzz ok")
