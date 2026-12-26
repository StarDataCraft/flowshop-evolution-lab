# Flow-shop solver, and the lab that evolved it

**Got jobs, machines and a table of times? This finds an order that finishes early.** It also shows how 253,803 machine-made algorithms competed to get there, including every one that cheated.

![Schedule produced by the solver](solver/example_schedule.svg)

## Use it
```
git clone https://github.com/StarDataCraft/flowshop-evolution-lab
cd flowshop-evolution-lab
pip install ./solver
flowshop solver/example.csv --seconds 1 --gantt schedule.svg --out schedule.csv
```
```
Order:    Cover > Hinge > Panel > Door > Frame > Housing > Shaft > Bracket
Finish:   179  (order as listed: 224)
```
The table is a CSV with one row per job and one column per machine. Header and name columns are optional. In Python:
```python
from flowshop_solver import solve
result = solve([[3, 2], [1, 4]], seconds=0.5)   # result.order, result.makespan
```
It fits when every job visits the machines in the same sequence and all machines process jobs in the same order. It does not handle setup times, due dates or parallel machines.

## What we found
- **Without a referee, the winners cheat.** All ten unchecked searches settled on scheduling nothing and reporting a finish time of zero.
- **One small rule did most of the work.** When two positions finish equally early, keep the one with more slack. That recovers 78% of evolution's gain over the 2007 algorithm.
- **Evolution beat two published algorithms** on 234 hidden instances: 0.60% from the reference schedule, against 0.78% and 0.85%.
- **Against a well-tuned human design the edge is tiny.** The distilled algorithm in this solver gives schedules 0.020% and 0.015% shorter in two blind tests, and ties on the Taillard benchmark.

Similar tie-breaking rules were already published. This work was produced with an AI system (Claude) and is not peer reviewed.

## Explore
| I want to | Go to |
|---|---|
| Read the paper | [paper/paper.pdf](paper/paper.pdf) |
| Race the algorithms in a browser | [Live lab](https://stardatacraft.github.io/flowshop-evolution-lab/lab/) in [English](https://stardatacraft.github.io/flowshop-evolution-lab/lab/?lang=en), [中文](https://stardatacraft.github.io/flowshop-evolution-lab/lab/?lang=zh), [日本語](https://stardatacraft.github.io/flowshop-evolution-lab/lab/?lang=ja) or [Deutsch](https://stardatacraft.github.io/flowshop-evolution-lab/lab/?lang=de), or locally: `cd lab && python3 -m http.server` |
| See every experiment and its limits | [docs/REPORT.md](docs/REPORT.md) |
| Rerun or extend the evolution | [docs/LAB_MANUAL.md](docs/LAB_MANUAL.md) |
| 阅读中文摘要 | [docs/EXEC_SUMMARY_zh.md](docs/EXEC_SUMMARY_zh.md) |

## License
MIT, see [LICENSE](LICENSE). Taillard's instance seeds and the best-known values in `data/taillard.json` come from the sources named in that file.
