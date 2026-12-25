# Algorithm Evolution Lab

Evolves scheduling algorithms for the permutation flow shop (minimise makespan), verifies every one, and measures whether improvements generalise. No LLM, API key or network access is needed to run it.

## Quick start
```
pip install numpy scipy hypothesis pytest      # Python 3.10+, gcc, make
make && python3 -m pytest -q tests
python3 -m ael.cli arena "IG_RS (2007)" "IG_ALL (2017)" tuned evolved
python3 -m ael.cli evolve --strategy mapelites --seed 1
python3 -m ael.cli lineage a17794ac5d08 --run discovery2-1
python3 -m ael.cli query --status "rejected%" --limit 10
python3 -m ael.cli failures --cause MISREPORT
cd lab && python3 -m http.server               # interactive page at http://localhost:8000
```
`lineage`, `query` and `failures` read `results/lab.sqlite`. Unpack it once with `xz -dk results/lab.sqlite.xz`.

## Layout
| Path | Role |
|---|---|
| `ael/dsl.py` | FlowDSL: typed JSON programs, random generation, type checker, compiler, pretty printer |
| `ael/operators.py` | Mutation, recombination, failure-driven repair |
| `ael/verify.py` | Correctness gate, counterexample minimiser, deep audit |
| `ael/reference.py` | Independent slow Python interpreter and evaluator |
| `kernel/pfsp.c` | Fast interpreter, native reference IG, evaluator |
| `ael/evaluate.py`, `ael/kernel.py` | Benchmark runner |
| `ael/instances.py` | Development, validation, hidden and Taillard workloads |
| `ael/search.py` | Seven search strategies on one budget |
| `ael/discover.py` | Main search: racing, fresh seeds, streamed instances, clone removal |
| `ael/simplify.py` | Ablation and simplification |
| `ael/store.py` | SQLite archive and genealogy |
| `ael/sandbox.py` | Process isolation with CPU, memory and wall limits |
| `experiments/` | One script per experiment; outputs in `results/` |
| `lab/` | Interactive page and its browser engine |
| `docs/` | Report, roadmap, Chinese summary |

## How a program works
A program has an `init` block and a `loop` block. Statements act on the current sequence, a pool of unscheduled jobs, an incumbent and the best record: SORT, INSERT, REMOVE, LSINS, LSSWAP, SHAKE, EVAL, ACCEPT, IF, REPEAT, RESTART. Expressions are typed by context (pool, sequence, tie, state). Candidates are data interpreted by a bounded kernel; no generated source code is executed.

The language deliberately permits wrong programs, for example ones that forget to reinsert jobs or report a stale makespan. The verifier decides correctness, not the grammar.

## Cost model
Budgets are counted in cells: one max-plus update of one (job, machine) entry, plus interpreter overheads. The default is 300·n²·m cells, about 4 ms for 50 jobs × 10 machines here. Quality results therefore do not depend on machine speed or load. `experiments/calibrate_cost.py` checks cells against time.

## Reproducing
Run in this order: `calibrate_cost`, `exp_strategies`, `analyze_strategies`, `tune_baseline`, `exp_noise`, `analyze_noise`, `run_discovery`, `freeze`, `hidden_test`, `analyze_hidden`, `challenge`, `exp_pareto`, `confirm`, `mechanism`, `build_lab`, each as `PYTHONPATH=.:experiments python3 experiments/<name>.py`. Allow about 6 hours on 2 cores. `run_discovery` and `freeze` hold the round-2 configuration; round 1 is preserved as `results/*_round1.*`. `freeze.py` and `run_discovery.py` need `results/frozen_round1.json`, which is included. `hidden_test.py` refuses to run while its output exists. Timings vary by machine; seeded quality results should not.
