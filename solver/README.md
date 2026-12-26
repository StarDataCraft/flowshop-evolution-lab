# flowshop-solver
Permutation flow-shop scheduling: a job-by-machine table in, a verified schedule out. No dependencies.

`flowshop times.csv --seconds 2 --gantt schedule.svg --out schedule.csv`

`solve(times, seconds, seed)` returns `order`, `makespan`, `lower_bound` and `gap`. Every result is recomputed before it is returned. Results are heuristic: `gap` bounds the distance to the best possible schedule. A C extension is built when a compiler is available; otherwise a slower Python engine runs. Timing depends on the machine, so the same seed can give different orders.

Algorithm: iterated greedy with slack tie-breaking. Evidence: https://github.com/StarDataCraft/flowshop-evolution-lab
