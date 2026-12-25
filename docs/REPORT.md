# Research report: can algorithms be evolved into general improvements?

## Answer
Partly. (See the follow-up section for the later distilled algorithm.) Evolution produced a scheduling algorithm that beats two published iterated-greedy algorithms on hidden data at a small, equal compute budget. It did not convincingly beat a carefully tuned version of the same human design. About 78% of its gain over the 2007 algorithm comes from one transferable rule, which belongs to a known family of ideas.

## Problem and choice of domain
| Domain considered | Baselines | Exact check | Structural room | Decision |
|---|---|---|---|---|
| Permutation flow shop | NEH, IG_RS, IG_ALL | Yes | High | **Chosen** |
| Sorting | Very strong | Yes | Low; hardware effects dominate | Rejected |
| Online bin packing | Good | Yes | Mostly one priority function | Rejected |
| Graph colouring | Good | Yes | High | Backup; weaker instance generators |

The comparison was a judgement by the author, not an experiment. Taillard's 110 instances up to 200 jobs × 20 machines were regenerated from published seeds and compared with published best-known values. Our NEH averages on the 20×5, 20×10, 20×20 and 50×5 groups are 3.30, 4.60, 3.73 and 0.73%.

Quality is the percentage by which a schedule's makespan exceeds a reference ("gap"). References are published best-known values for Taillard and long IG_ALL runs elsewhere, so a gap is not a distance to a proven optimum.

## Correctness
- Every benchmark run is checked: the output must be a permutation and the claimed makespan must equal an independent recomputation.
- A gate of 13 edge and small instances runs first. Instances up to 6 jobs have brute-force optima.
- The C kernel is compared with a separate Python interpreter: 400 random programs per test run, plus 300 random instances for each finalist. All matched, including compute counts.
- Metamorphic tests cover scaling, machine reversal and monotonicity. Memory safety was fuzzed with 6,000 programs under ASAN and UBSAN.
- 35,770 of 253,803 candidates were rejected: 30,525 incomplete, 5,191 misreported, 54 with no result. (The failure log also holds one late failure, below.)
- One elite passed the gate and six full blocks before misreporting on fresh seeds. The search crashed; it now evicts and archives such candidates.

## Baselines
Published: NEH, IG_RS (d=4, T=0.4), IG_ALL (d=2, T=0.7). A native C IG_RS written separately gave identical averages to the interpreted one. The **tuned IG** is the best of 480 configurations (removal size, temperature, partial local search, tie rule, neutral moves), tuned on the same development data. Selected: d=6, T=0.4, neutral moves, most-slack tie rule.

## Experiments 1 and 2: strategies (10 seeds, 24,000 instance-runs each)
| Strategy | Search score | Validation gap | 95% CI | Families kept |
|---|---|---|---|---|
| Random | 0.442 | 0.504 | 0.472 to 0.537 | 16.8 |
| Mutation | 0.297 | 0.458 | 0.419 to 0.497 | 2.6 |
| + recombination (GA) | 0.324 | 0.482 | 0.436 to 0.542 | 1.6 |
| GA, performance-guided | 0.362 | 0.538 | 0.460 to 0.622 | 1.8 |
| GA, islands | 0.350 | 0.491 | 0.437 to 0.549 | 4.1 |
| GA, niches (MAP-Elites) | 0.321 | 0.464 | 0.440 to 0.490 | 24.0 |
| Multi-objective (NSGA-II) | 0.361 | 0.558 | 0.471 to 0.654 | 6.6 |

No pairwise validation difference is significant after Holm correction. Evolution improved its own score without a proven gain. Diversity preserved families but no significant quality benefit was found.

## Experiment 1b: why did search stagnate? (8 seeds, 80,000 instance-runs)
| Proposals | Scoring | Validation gap |
|---|---|---|
| Random | Fixed seeds | 0.462 |
| Evolved | Fixed seeds | 0.477 |
| Random | Fresh seeds, racing | 0.418 |
| Evolved | Fresh seeds, racing | **0.403** |

Evolved + fresh beats random + fixed (Holm p = 0.035). Evolved versus random proposals under the same fresh scoring is **not** significant (p = 0.38). Measurement mattered more than inheritance.

## Experiment 3: correctness gating (10 seeds)
| Gate | Outcome |
|---|---|
| None | All 10 winners schedule nothing and claim makespan 0; no verified program among the final elites |
| Completeness only | 1 of 10 winners misreports on fresh validation runs |
| Strict | All winners valid; rejections cost 0.3% of the budget |
| Strict + repair | 38 of 47 repairs succeed per run; no change in final quality |

## Main discovery
Round 1 (fixed development instances) stalled: elites filled with behavioural clones, and the best evolved program did not beat the tuned IG on validation (0.362 against 0.341). Round 2 drew new instances for every block and removed clones by behaviour. In round 2, 16 evolved finalists beat the best tuned IG on 96 new validation instances. The winner came from a run seeded only with published baselines.

Validation data for round 2 was new. The hidden set was not opened until round 2 was frozen.

Champion after automatic simplification:
```
init:  insert jobs at best position (tie: least slack), re-optimise ±2 neighbours
loop:  remove 2 random jobs
       one strict pass of insertion local search on the partial sequence
       reinsert
       remove 1 random job, reinsert, re-optimise ±2 neighbours
       insertion local search to a local optimum, accepting equal moves,
         tie = position − slack  (prefers most slack)
       keep if not worse, else revert
```
It has no temperature parameter.

## Experiment 4: generalisation
Hidden test: 124 instances from an OS-random salt drawn after the freeze, plus 110 Taillard instances; 20 seeds each. Average gap (%):

| Algorithm | Like training | Smaller | Larger | New distributions | Taillard | All |
|---|---|---|---|---|---|---|
| **Evolved** | 0.361 | 0.082 | 0.333 | 0.438 | 0.892 | **0.602** |
| Tuned IG | 0.360 | 0.044 | 0.388 | 0.476 | 0.907 | 0.619 |
| IG_ALL (2017) | 0.498 | 0.063 | 0.524 | 0.627 | 1.101 | 0.776 |
| IG_RS (2007) | 0.546 | 0.099 | 0.589 | 0.725 | 1.183 | 0.852 |
| NEH | 2.588 | 1.898 | 1.782 | 2.175 | 3.502 | 2.795 |

| Evolved minus | Hidden (234) | Corrected p | Post-hoc confirmation (1,500 new) | Corrected p |
|---|---|---|---|---|
| IG_RS | −0.251 [−0.307, −0.199] | < 1e-12 | −0.216 [−0.237, −0.196] | < 1e-12 |
| IG_ALL | −0.174 [−0.220, −0.131] | < 1e-12 | −0.145 [−0.162, −0.128] | < 1e-12 |
| Tuned IG | −0.017 [−0.045, +0.009] | 1.0 | −0.008 [−0.020, +0.004] | 0.065 |

Against the tuned IG the lead shrank from 0.030 (development) and 0.034 (validation) to 0.017 and then 0.008. That is a practical tie. On hidden instances of 8 to 15 jobs, evolved is behind both the tuned IG and IG_ALL, not significantly.

## Experiment 5: multiple objectives
216 trade-off programs from ten searches were re-measured on validation data.
- Final and early quality are nearly unrelated (Spearman 0.13): the best algorithm depends on the deadline.
- Average and worst-workload quality move together (0.997), so robustness as defined here is not a separate objective.
- 74% of each run's front stayed non-dominated.
- Memory did not discriminate: all programs use the same kernel buffers (about 50 KB for 200×10). A real memory trade-off needs a different kernel.

## Adversarial checks
| Objection | Test | Finding |
|---|---|---|
| Unfair cost model | Equal wall time, 120 new instances | Evolved ahead of tuned by 0.055 [0.001, 0.108]; time per cell similar |
| Suspicious result | First wall-time test showed −0.114 | Same instances gave −0.119 with counted work: instance luck |
| Only works at one budget | 0.1× to 10× budget | Ties tuned IG throughout; lead over IG_ALL is gone at 10× |
| Hidden weakness | Evolved 20×5 instances against it | Losses up to 2.2% found; attacks on the tuned IG found up to 1.7% |
| Needless complexity | Component ablation | Neutral moves and slack tie rule matter (+0.077, +0.068); double removal and ±2 re-optimisation do not measurably help |
| Simpler alternative | IG_RS + slack rule | Recovers 0.168 of 0.216 gain (78%) |
| Reproducibility | Replay of one search | All 1,013 candidates identical |

## Was the rule discovered?
"Slack rule" means accepting equal-makespan insertion moves and breaking ties towards most slack. SLACK and neutral moves were building blocks I put in the language, and the combination was also in the human tuning grid. About 0.8% of random programs contain it. It appears in 10 of 78 champions from evolutionary runs not seeded with it, so evolution enriched it about 15-fold but usually missed it. Tie-breaking rules for insertion heuristics are an established topic (Fernandez-Viagas & Framinan 2014; Benavides & Vera 2022). No novelty is claimed.

## Follow-up: the 2014 rule as an opponent, and a distilled algorithm
The idle-time rule of Fernandez-Viagas & Framinan (FF) was implemented in both interpreters. It was tested with published parameters and tuned over 120 configurations covering several readings of the paper. A **distilled** algorithm was written by hand from the ablation results: remove 2 jobs, one strict insertion pass on the partial sequence, reinsert, local search with the slack rule, keep if not worse. It is `minimal` in `experiments/versus_ff.py` and ships in `solver/`.

Relative makespan difference in percent, budget 300·n²·m, negative is better:

| Comparison | Test 1 (1,500 new) | Test 2 (2,400 new) |
|---|---|---|
| Distilled vs tuned IG | −0.020 [−0.029, −0.011] | −0.015 [−0.024, −0.006] |
| Distilled vs tuned IG + FF | −0.035 [−0.046, −0.024] | −0.024 [−0.034, −0.014] |
| Distilled vs IG_ALL | −0.146 [−0.159, −0.133] | −0.149 [−0.161, −0.137] |
| Evolved champion vs IG_RS + FF | −0.158 [−0.177, −0.139] | not run |
| Evolved champion vs tuned IG | +0.001 [−0.013, +0.014] | not run |

At one third and 3.3 times the budget, the interval against the tuned IG includes zero. On Taillard the distilled and tuned algorithms tie (0.907% and 0.901%). The advantage over the tuned design is replicated but very small, and hand distillation, not evolution alone, produced it.

## Limits and unmet points
1. The 2022 published tie-breaking rules were not reimplemented. FF was coded from the paper's formulas, not the authors' code.
2. The evolved champion itself only ties the tuned human design.
3. The memory trade-off was measured but is uninformative.
4. Compute budgets are small (milliseconds). Conclusions do not extend to long runs.
5. Multiplicity: Experiment 1b, the confirmation test and mechanism transfer were designed after seeing earlier results.
6. Only one problem was studied in depth.
7. Search budgets exclude the cost of computing reference and anchor scores.
8. Testing cannot prove a stochastic program correct: one latent bug survived six full benchmark blocks.

## Sources
- Taillard seeds and generator: https://www.brunel.ac.uk/~mastjjb/jeb/orlib/files/flowshop2.txt
- Best-known values: https://zenodo.org/records/18514248
- IG_ALL: Dubois-Lacoste, Pagnozzi, Stützle, Computers & OR 81 (2017) 160-166
- IG_RS: Ruiz, Stützle, EJOR 177 (2007) 2033-2049
- Tie-breaking: Fernandez-Viagas, Framinan (2014), https://idus.us.es/handle/11441/95265; Benavides, Vera (2022), EJOR 297, 407-421
