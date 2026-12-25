"""flowshop times.csv [--seconds 2] [--out schedule.csv] [--gantt schedule.svg]"""
import argparse, csv, sys
from xml.sax.saxutils import escape
from . import solve, timeline
def read(path):
    """CSV with one row per job. A header row and a first column of job names are detected."""
    with open(path, newline="", encoding="utf-8-sig") as f: rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not rows: raise ValueError("the file is empty")
    def num(s):
        try: float(s); return True
        except ValueError: return False
    header = rows.pop(0) if not all(num(c) for c in rows[0][1:]) or (len(rows) > 1 and not num(rows[0][0]) and num(rows[1][0])) else None
    if not rows: raise ValueError("no job rows found")
    named = not all(num(r[0]) for r in rows) or (header is not None and header[0].strip().lower() in ("", "job", "jobs", "id", "name", "工件", "工单", "任务"))
    names = [r[0].strip() if named else f"Job {k + 1}" for k, r in enumerate(rows)]; body = [r[1:] if named else r for r in rows]
    for k, r in enumerate(body):
        for c in r:
            if not num(c): raise ValueError(f"row for {names[k]!r} contains {c!r}, which is not a number")
    machines = [c.strip() for c in (header[1:] if named else header)] if header else [f"M{i + 1}" for i in range(len(body[0]))]
    return names, machines, [[float(c) for c in r] for r in body]
def gantt(path, names, machines, tl, end):
    W, H, L = 1100, 34, 110; pal = ["#1240e0", "#f47230", "#00b894", "#8a8fa0", "#f2a600", "#6a4ce2"]; pos = {}
    for j, *_ in tl: pos.setdefault(j, len(pos))
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + L + 20} {H * len(machines) + 40}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>']
    for i, m in enumerate(machines): o.append(f'<text x="8" y="{i * H + 27}">{escape(m)}</text>')
    for j, i, s, e in tl:
        if e > s:
            w = (e - s) / (end or 1) * W; o.append(f'<g><title>{escape(names[j])}: {s:g} to {e:g}</title><rect x="{L + s / (end or 1) * W:.2f}" y="{i * H + 8}" width="{max(w - .6, .4):.2f}" height="{H - 6}" fill="{pal[pos[j] % 6]}"/>' + (f'<text x="{L + s / end * W + 4:.2f}" y="{i * H + 27}" fill="#fff">{escape(names[j])}</text>' if w > 8 * len(names[j]) + 8 else "") + "</g>")
    o.append(f'<text x="{L}" y="{H * len(machines) + 28}">0</text><text x="{L + W}" y="{H * len(machines) + 28}" text-anchor="end">{end:g}</text></svg>')
    open(path, "w", encoding="utf-8").write("".join(o))
def main(argv=None):
    a = argparse.ArgumentParser(prog="flowshop", description=__doc__); a.add_argument("table"); a.add_argument("--seconds", type=float, default=2); a.add_argument("--seed", type=int, default=0); a.add_argument("--out"); a.add_argument("--gantt"); a = a.parse_args(argv)
    try: names, machines, T = read(a.table); r = solve(T, a.seconds, a.seed)
    except (ValueError, OSError) as e: sys.exit(f"flowshop: {e}")
    tl = timeline(T, r.order); base = max(e for *_, e in timeline(T, range(len(T))))
    print("Order:   ", " > ".join(names[j] for j in r.order)); print(f"Finish:   {r.makespan:g}  (order as listed: {base:g})"); print(f"No schedule can beat {r.lower_bound:g}; this one is within {100 * r.gap:.1f}% of that.")
    if r.engine == "python": print("Note: running the slower pure-Python engine (no compiled extension found).")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["position", "job", "machine", "start", "end"]); w.writerows([r.order.index(j) + 1, names[j], machines[i], f"{s:g}", f"{e:g}"] for j, i, s, e in tl)
    if a.gantt: gantt(a.gantt, names, machines, tl, r.makespan)
if __name__ == "__main__": main()
