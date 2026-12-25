import itertools, random, pytest, flowshop_solver as fs
from flowshop_solver import cli
def rnd(n, m, s): r = random.Random(s); return [[r.randint(0, 99) for _ in range(m)] for _ in range(n)]
@pytest.fixture(params=["c", "python"])
def engine(request, monkeypatch):
    if request.param == "python": monkeypatch.setattr(fs, "_core", None)
    elif fs._core is None: pytest.skip("not compiled")
    return request.param
def test_matches_brute_force(engine):
    for s in range(12):
        T = rnd(1 + s % 7, 1 + s % 4, s); r = fs.solve(T, .05, s); assert r.engine == engine
        assert r.makespan == min(fs.makespan(T, q) for q in itertools.permutations(range(len(T)))) >= r.lower_bound
def test_large_valid_and_on_time(engine):
    import time; T = rnd(60, 10, 1); t = time.time(); r = fs.solve(T, .5); assert sorted(r.order) == list(range(60)) and time.time() - t < 2 and r.makespan == fs.makespan(T, r.order)
def test_decimals(): r = fs.solve([[1.5, 2.25], [0.5, 4]], .02); assert r.makespan == 6.75
def test_zero(): assert fs.solve([[0, 0], [0, 0]], .01).makespan == 0
@pytest.mark.parametrize("bad", [[], [[]], [[1, 2], [3]], [[-1, 2]], [[float("nan")]]])
def test_rejects(bad):
    with pytest.raises(ValueError): fs.solve(bad, .01)
@pytest.mark.parametrize("text,names,k", [("3,2\n1,4\n", ["Job 1", "Job 2"], 2), ("job,cut,weld\nA,3,2\nB,1,4\n", ["A", "B"], 2), ("A,3,2\nB,1,4\n", ["A", "B"], 2), ("工件,下料,焊接\n甲,3,2\n乙,1,4\n", ["甲", "乙"], 2), ("cut,weld\n3,2\n1,4\n", ["Job 1", "Job 2"], 2)])
def test_csv(tmp_path, text, names, k, capsys):
    p = tmp_path / "t.csv"; p.write_text(text, encoding="utf-8"); n, m, T = cli.read(p); assert n == names and T == [[3, 2], [1, 4]] and len(m) == k
    cli.main([str(p), "--seconds", ".02", "--out", str(tmp_path / "o.csv"), "--gantt", str(tmp_path / "g.svg")]); assert "Finish:   7" in capsys.readouterr().out and (tmp_path / "g.svg").read_text(encoding="utf-8").startswith("<svg")
