"""Permutation flow-shop scheduling: every job visits machines 1..m in order, all machines share one job order."""
import array, time, random
from dataclasses import dataclass
from typing import List, Sequence
try:
    from . import _core
except ImportError:
    _core = None
__all__ = ["solve", "makespan", "timeline", "lower_bound", "Schedule"]

@dataclass
class Schedule:
    order: List[int]      # job indices in processing order
    makespan: float       # recomputed from the table, never taken from the search
    lower_bound: float    # no schedule can finish earlier than this
    iterations: int
    engine: str           # "c" or "python"
    @property
    def gap(self): return 0.0 if self.lower_bound == 0 else self.makespan / self.lower_bound - 1

def timeline(times, order):
    """[(job, machine, start, end), ...] for the given order."""
    free = [0] * len(times[0]); out = []
    for j in order:
        t = 0
        for i, x in enumerate(times[j]):
            s = max(t, free[i]); t = free[i] = s + x; out.append((j, i, s, t))
    return out
def makespan(times, order): return max((e for *_, e in timeline(times, order)), default=0)
def lower_bound(times):
    n, m = len(times), len(times[0])
    return max(max(sum(r) for r in times), max(sum(r[i] for r in times) + min(sum(r[:i]) for r in times) + min(sum(r[i+1:]) for r in times) for i in range(m)))

def _check(times):
    if not times or not times[0]: raise ValueError("the table needs at least one job and one machine")
    m = len(times[0])
    for k, r in enumerate(times):
        if len(r) != m: raise ValueError(f"job {k + 1} has {len(r)} times, expected {m}")
        for x in r:
            if not (0 <= x < float("inf")): raise ValueError(f"job {k + 1} has an invalid time: {x!r}")

def solve(times: Sequence[Sequence[float]], seconds: float = 1.0, seed: int = 0) -> Schedule:
    """Find a job order with a short makespan within a time limit. Decimals are supported to 3 places in the search."""
    times = [list(r) for r in times]; _check(times)
    whole = all(float(x).is_integer() for r in times for x in r); k = 1 if whole else 1000
    T = [[int(round(x * k)) for x in r] for r in times]
    if max(map(max, T)) * len(T) * len(T[0]) > 1 << 60: raise ValueError("times are too large")
    if _core: order, claimed, it = _core.solve(array.array("q", [x for r in T for x in r]).tobytes(), len(T), len(T[0]), float(seconds), seed); eng = "c"
    else: order, claimed, it = _python(T, seconds, seed); eng = "python"
    if sorted(order) != list(range(len(T))) or makespan(T, order) != claimed: raise RuntimeError("internal check failed; please report this input")
    return Schedule(order, makespan(times, order), lower_bound(times), it, eng)

def _python(p, seconds, seed):
    """Same algorithm without a compiler; much slower, so it explores fewer schedules in the same time."""
    R = random.Random(seed); end = time.monotonic() + seconds; m = len(p[0]); n = len(p)
    def best(seq, j, slack):
        L = len(seq); E = [[0] * m]; Q = [[0] * m for _ in range(L + 1)]
        for x in seq:
            v = 0; r = []
            for a, t in zip(E[-1], p[x]): v = (a if a > v else v) + t; r.append(v)
            E.append(r)
        for k in range(L - 1, -1, -1):
            v = 0; a = Q[k + 1]; t = p[seq[k]]; r = Q[k]
            for i in range(m - 1, -1, -1): v = (a[i] if a[i] > v else v) + t[i]; r[i] = v
        lo = None
        for k in range(L + 1):
            v = c = z = 0
            for a, b, t in zip(E[k], Q[k], p[j]):
                v = (a if a > v else v) + t; w = v + b; z += w
                if w > c: c = w
            sl = c * m - z
            if lo is None or c < lo or (c == lo and slack and sl > bs): lo, bs, bp = c, sl, k
        return bp, lo
    def local(seq, c, once, neutral):
        for _ in range(1 if once else 50):
            imp = False; jobs = seq[:]; R.shuffle(jobs)
            for j in jobs:
                if len(seq) < 2: return seq, c
                k = seq.index(j); seq.pop(k); b, v = best(seq, j, neutral)
                if v < c: seq.insert(b, j); c = v; imp = True
                else: seq.insert(b if v == c and neutral else k, j)
                if time.monotonic() >= end: return seq, c
            if not imp: break
        return seq, c
    seq = []; c = 0; it = 0
    for j in sorted(range(n), key=lambda j: -sum(p[j])): k, c = best(seq, j, False); seq.insert(k, j)
    seq, c = local(seq, c, False, True); inc, ic, top, bc = seq[:], c, seq[:], c
    while n > 2 and time.monotonic() < end:
        it += 1; out = [seq.pop(R.randrange(len(seq))) for _ in range(2)]; seq, _ = local(seq, makespan(p, seq), True, False)
        for j in out: k, c = best(seq, j, False); seq.insert(k, j)
        seq, c = local(seq, c, False, True)
        if c < bc: top, bc = seq[:], c
        if c <= ic: inc, ic = seq[:], c
        else: seq, c = inc[:], ic
    return top, bc, it
