"""Isolated execution: every search run is a separate process with hard CPU, memory and wall limits."""
import multiprocessing as mp, resource, traceback, queue as Q
def _child(q,fn,args,kw,cpu,mem):
    resource.setrlimit(resource.RLIMIT_AS,(mem,mem)); resource.setrlimit(resource.RLIMIT_CPU,(cpu,cpu+5)); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    try: q.put(("ok",fn(*args,**kw)))
    except BaseException: q.put(("error",traceback.format_exc()))
def pmap(jobs,workers=2,cpu=3000,mem=3<<30,wall=3600,on_result=None):
    """jobs: (key, fn, args, kwargs). Yields via on_result(key,status,value); a crash or timeout costs one job, not the lab."""
    import time
    ctx=mp.get_context("fork"); todo=list(jobs); live={}
    while todo or live:
        while todo and len(live)<workers:
            k,fn,a,kw=todo.pop(0); q=ctx.Queue(); p=ctx.Process(target=_child,args=(q,fn,a,kw,cpu,mem)); p.start(); live[k]=(p,q,time.time())
        for k,(p,q,t) in list(live.items()):
            try: s,v=q.get(timeout=.05)
            except Q.Empty:
                if p.is_alive() and time.time()-t<wall: continue
                if p.is_alive(): p.kill(); s,v="timeout",None
                else:
                    try: s,v=q.get(timeout=1)
                    except Q.Empty: s,v="crash",p.exitcode
            p.join(); del live[k]
            if on_result: on_result(k,s,v)
