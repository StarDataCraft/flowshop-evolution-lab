"""SQLite archive: runs, candidates (with genealogy), failures, evaluations."""
import sqlite3, json, time
SCHEMA="""
CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY, experiment TEXT, strategy TEXT, seed INT, budget INT, config TEXT, seconds REAL);
CREATE TABLE IF NOT EXISTS candidates(run_id TEXT, idx INT, pid TEXT, parent1 TEXT, parent2 TEXT, ops TEXT, family TEXT, status TEXT,
  fitness REAL, self_fitness REAL, fast REAL, worst REAL, complexity INT, spent INT, prog TEXT, PRIMARY KEY(run_id,idx));
CREATE INDEX IF NOT EXISTS i_pid ON candidates(pid);
CREATE INDEX IF NOT EXISTS i_fit ON candidates(run_id,fitness);
CREATE TABLE IF NOT EXISTS failures(run_id TEXT, pid TEXT, cause TEXT, detail TEXT, repaired_to TEXT);
CREATE TABLE IF NOT EXISTS evals(tag TEXT, algo TEXT, instance TEXT, grp TEXT, seed INT, value INT, ref INT, cells INT, extra TEXT);
"""
def connect(path): c=sqlite3.connect(path,timeout=120); c.executescript(SCHEMA); return c
def save_run(path,res):
    c=connect(path); rid=res["run_id"]
    c.execute("DELETE FROM candidates WHERE run_id=?",(rid,)); c.execute("DELETE FROM failures WHERE run_id=?",(rid,))
    c.execute("INSERT OR REPLACE INTO runs VALUES(?,?,?,?,?,?,?)",(rid,res["experiment"],res["strategy"],res["seed"],res["budget"],json.dumps(res["config"]),res["seconds"]))
    c.executemany("INSERT INTO candidates VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",res["rows"]); c.executemany("INSERT INTO failures VALUES(?,?,?,?,?)",res["fails"]); c.commit(); c.close()
