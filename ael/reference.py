"""Slow independent reference: textbook makespan and a second DSL interpreter that
walks the JSON tree and evaluates every insertion by full recomputation (no
Taillard acceleration, no shared code with the C kernel)."""
import math
M64=(1<<64)-1
def makespan(p,perm):
    if len(perm)==0: return 0
    c=[0]*len(p[0])
    for j in perm:
        t=0
        for i,x in enumerate(p[j]): t=max(t,c[i])+int(x); c[i]=t
    return c[-1]
def lower_bound(p):
    n,m=len(p),len(p[0]); return int(max(max(sum(map(int,r)) for r in p),
        max(sum(int(p[j][i]) for j in range(n))+min(sum(map(int,p[j][:i])) for j in range(n))+min(sum(map(int,p[j][i+1:])) for j in range(n)) for i in range(m))))
def brute(p):
    from itertools import permutations
    return min(makespan(p,q) for q in permutations(range(len(p))))
class Stop(Exception): pass
class Ref:
    def __init__(s,prog,p,seed,budget):
        s.p=[[int(x) for x in r] for r in p]; s.n=len(s.p); s.m=len(s.p[0]); s.g=seed&M64; s.B=budget; s.cells=0; s.prog=prog
        n,m=s.n,s.m; av=sum(map(sum,s.p))/(n*m); s.av=av if av>0 else 1.0; s.jf=[]
        for r in s.p:
            mu=sum(r)/m; v=0.0
            for x in r: v+=(x-mu)*(x-mu)
            s.jf.append(dict(TOT=mu/s.av,SD=math.sqrt(v/m)/s.av,SLOPE=sum((2*i-(m-1))*x for i,x in enumerate(r))/(float(m)*m*s.av),FIRST=r[0]/s.av,LAST=r[-1]/s.av,MAXP=max(r)/s.av))
        s.cur=[]; s.val=0; s.pool=list(range(n)); s.inc=[]; s.incpool=[]; s.incval=0; s.best=None; s.bestval=0; s.stag=0; s.stop=False
    def rn(s):
        s.g=(s.g+0x9E3779B97F4A7C15)&M64; z=s.g; z=((z^(z>>30))*0xBF58476D1CE4E5B9)&M64; z=((z^(z>>27))*0x94D049BB133111EB)&M64; return z^(z>>31)
    def ru(s): return (s.rn()>>11)*(1.0/9007199254740992.0)
    def ri(s,k): return s.rn()%k
    def ch(s,c):
        s.cells+=c
        if s.cells>=s.B: s.stop=True
    def ev(s,e,x):
        def g(e):
            o=e[0]
            if o=="c": return float(e[1])
            if o=="RND": return s.ru()
            if o=="LNR": return math.log(s.ru()+1e-300)
            if len(e)==1: return x[o]
            a=g(e[1])
            if o=="neg": return -a
            if o=="abs": return abs(a)
            b=g(e[2])
            if o=="+": return a+b
            if o=="-": return a-b
            if o=="*": return a*b
            if o=="/": return a if abs(b)<1e-9 else a/b
            if o=="min": return a if a<b else b
            if o=="max": return a if a>b else b
            return 1.0 if a>b else 0.0
        try: v=g(e)
        except OverflowError: return 0.0
        return v if math.isfinite(v) else 0.0
    def nodes(s,e): return 1+sum(s.nodes(a) for a in e[1:] if isinstance(a,list))
    def has(s,e,names): return e[0] in names or any(s.has(a,names) for a in e[1:] if isinstance(a,list))
    def heads(s,seq):
        c=[0]*s.m
        for j in seq:
            t=0
            for i in range(s.m): t=max(t,c[i])+s.p[j][i]; c[i]=t
        return c
    def tails(s,seq):
        c=[0]*s.m
        for j in reversed(seq):
            t=0
            for i in reversed(range(s.m)): t=max(t,c[i])+s.p[j][i]; c[i]=t
        return c
    def bi(s,job,tie,w):
        nc=len(s.cur); C=[makespan(s.p,s.cur[:k]+[job]+s.cur[k:]) for k in range(nc+1)]; s.ch(s.m*(3*nc+1)); lo=min(C)
        if tie is None: k=C.index(lo); return k,C[k]
        need=s.has(tie,("GAPIN","SLACK","FSUM")); bp=None; cnt=0
        for k in range(nc+1):
            if w<=0 and C[k]!=lo: continue
            cnt+=1; x=dict(s.jf[job]); x["POSF"]=k/nc if nc else 0.0
            if need:
                a=s.heads(s.cur[:k]); f=s.heads(s.cur[:k]+[job]); b=s.tails(s.cur[k:])
                x["GAPIN"]=sum(f[i]-s.p[job][i]-a[i] for i in range(s.m))/s.av; x["SLACK"]=sum(C[k]-f[i]-b[i] for i in range(s.m))/s.av; x["FSUM"]=sum(f)/s.av
            if s.has(tie,("FF","FFK")):
                a=s.heads(s.cur[:k]); f=s.heads(s.cur[:k]+[job]); t=s.p[job]
                if k==nc: it=sum(f[i]-a[i]-t[i] for i in range(s.m))
                else:
                    e=s.heads(s.cur[:k+1]); pl=s.p[s.cur[k]]; g=s.heads(s.cur[:k]+[job,s.cur[k]])
                    it=sum(f[i]-e[i]+pl[i]-t[i]+(max(g[i-1]-f[i],0) if i else 0) for i in range(s.m))
                x["FF"]=it/s.av; x["FFK"]=0.0 if nc+1==s.n else it/s.av
            v=s.ev(tie,x)
            if w>0: v=C[k]/s.av+w*v
            if bp is None or v<bv: bp,bv=k,v
        s.ch(cnt*(4*s.nodes(tie)+(2*s.m if need else 0)+(2*s.m if s.has(tie,("FF","FFK")) else 0))); return bp,C[bp]
    def sx(s):
        pr=s.cells/s.B; return dict(DELTA=(s.val-s.incval)/s.av,GAPB=(s.incval-s.bestval)/s.av,PROG=min(1.0,pr),STAG=s.stag/s.n,NN=s.n/50.0,MM=s.m/10.0)
    def order(s,e):
        nc=len(s.cur); sv=s.has(e,("SAVE",))
        if sv: s.ch(3*nc*s.m); C=makespan(s.p,s.cur)
        s.ch(4*nc*s.nodes(e)+nc*nc//4); sc=[]
        for k,j in enumerate(s.cur):
            x=dict(s.jf[j]); x["POSQ"]=k/nc; x["SAVE"]=(C-makespan(s.p,s.cur[:k]+s.cur[k+1:]))/s.av if sv else 0.0; sc.append(s.ev(e,x))
        return [s.cur[k] for k in sorted(range(nc),key=lambda k:-sc[k])]
    def record(s):
        if s.best is None or s.val<s.bestval: s.best=list(s.cur); s.bestval=s.val; s.stag=0
        else: s.stag+=1
    def setinc(s): s.inc=list(s.cur); s.incpool=list(s.pool); s.incval=s.val
    def block(s,b):
        for t in b:
            if s.stop: return
            s.stmt(t)
    def stmt(s,t):
        k=t[0]; s.ch(20)
        if k=="SORT":
            sc={}
            for j in s.pool: sc[j]=s.ev(t[1],{**s.jf[j]})
            s.ch(4*len(s.pool)*s.nodes(t[1])+len(s.pool)**2//4); s.pool=sorted(s.pool,key=lambda j:-sc[j])
        elif k=="INSERT":
            w,re,tie=int(round(t[1]*100))/100.0,t[2],t[3]
            while s.pool and not s.stop:
                j=s.pool[0]; p,s.val=s.bi(j,tie,w); s.pool.pop(0); s.cur.insert(p,j)
                if re and len(s.cur)>2:
                    nb=[s.cur[q] for q in range(max(0,p-re),min(len(s.cur)-1,p+re)+1) if q!=p]
                    for jj in nb:
                        if s.stop: break
                        q=s.cur.index(jj); s.cur.pop(q); pp,C=s.bi(jj,tie,w)
                        if C<s.val: s.cur.insert(pp,jj); s.val=C
                        else: s.cur.insert(q,jj)
        elif k=="REMOVE":
            dv=s.ev(t[2],s.sx()); d=0 if dv<0 else len(s.cur) if dv>len(s.cur) else int(math.floor(dv+.5)); d=min(d,len(s.cur))
            if d<=0: return
            if t[1]==0:
                for _ in range(d): s.pool.append(s.cur.pop(s.ri(len(s.cur))))
            elif t[1]==1:
                a=s.ri(len(s.cur)-d+1); s.pool+=s.cur[a:a+d]; del s.cur[a:a+d]
            else:
                v=s.order(t[3])[:d]; s.pool+=v; s.cur=[j for j in s.cur if j not in v]
            s.ch(20*d)
        elif k=="LSINS":
            if len(s.cur)<2: return
            for _ in range(t[2] or 50):
                if s.stop: break
                imp=False
                if t[1]==2: jobs=s.order(t[5])
                else:
                    jobs=list(s.cur)
                    if t[1]==0:
                        for a in range(len(jobs)-1,0,-1): r=s.ri(a+1); jobs[a],jobs[r]=jobs[r],jobs[a]
                for j in jobs:
                    if s.stop: break
                    q=s.cur.index(j); s.cur.pop(q); p,C=s.bi(j,t[4],0)
                    if C<s.val: s.cur.insert(p,j); s.val=C; imp=True
                    elif C==s.val and t[3]: s.cur.insert(p,j)
                    else: s.cur.insert(q,j)
                if not imp: break
        elif k=="LSSWAP":
            nc=len(s.cur)
            if nc<2: return
            for _ in range(t[1] or 50):
                if s.stop: break
                imp=False
                for a in range(nc-1):
                    q=list(s.cur); q[a],q[a+1]=q[a+1],q[a]; C=makespan(s.p,q)
                    if C<s.val or (C==s.val and t[2]): imp|=C<s.val; s.cur=q; s.val=C
                s.ch(4*nc*s.m)
                if not imp: break
        elif k=="SHAKE":
            s.ch(20*t[1])
            if len(s.cur)<2: return
            for _ in range(t[1]): a=s.ri(len(s.cur)); b=s.ri(len(s.cur)); s.cur[a],s.cur[b]=s.cur[b],s.cur[a]
        elif k=="EVAL": s.ch(len(s.cur)*s.m); s.val=makespan(s.p,s.cur)
        elif k=="ACCEPT":
            s.record(); x=s.sx(); s.ch(4*s.nodes(t[1])+2*s.n)
            if s.val<=s.incval or s.ev(t[1],x)>0: s.setinc()
            else: s.cur=list(s.inc); s.pool=list(s.incpool); s.val=s.incval
        elif k=="IF": s.block(t[2] if s.ev(t[1],s.sx())>0 else t[3])
        elif k=="REPEAT":
            for _ in range(t[1]):
                if s.stop: break
                s.block(t[2])
        elif k=="RESTART":
            s.ch(4*s.n)
            if s.best is None: return
            s.cur=list(s.best); s.val=s.bestval; s.pool=[j for j in range(s.n) if j not in s.best]; s.setinc(); s.stag=0
    def run(s):
        s.block(s.prog["init"])
        if not s.stop or not s.pool: s.record(); s.setinc()
        if s.prog["loop"]:
            while not s.stop: s.block(s.prog["loop"])
        if not s.pool and len(s.cur)==s.n and (s.best is None or s.val<s.bestval): s.record()
        return s.best,s.bestval if s.best is not None else -1,s.cells
