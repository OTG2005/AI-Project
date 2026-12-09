# Sports Scheduler: GA and Memetic Algorithm for round-robin leagues

**26CSCI05I Logic & Artificial Intelligence · Fall 2026 · Group 36 · Project Idea 11: Sports Tournament Scheduling via a GA and an MA**

Team: Omar Ahmed Elmokhtar (leader) · Omar Farahat · Mohamed Soliman · Nancy Ahmed · Nour Eldeen Waheed

The program builds the fixture list of a **mirrored double round-robin** league: n teams (n even), 2(n − 1) rounds, every team plays every other team once at home and once away, and the second half repeats the first with home and away swapped. It looks for the schedule with the **shortest total travel** in which no team plays **more than 3 home or 3 away games in a row**. It compares two algorithms, as the project description asks:

- a **Genetic Algorithm (GA)**, built the Lab 7 way;
- a **Memetic Algorithm (MA)**: the same GA with a short local search applied to every child. Hill climbing comes from Lab 5, and simulated annealing is named in Lab 7.

Both are compared with a fixed **baseline** schedule built by the circle method.

**All the algorithm code is in one file: [`sports_tournament_algorithms_Code.py`](sports_tournament_algorithms_Code.py).** The tests and the experiment scripts import it and don't repeat any of its logic.

---

## 1. Quick start

You need Python 3.10 or newer; we used 3.13. The algorithms and the tests use only the standard library.

```
python sports_tournament_algorithms_Code.py --help
```

**Compare every algorithm on a 6-team league** where every pair of teams is distance 1 apart:

```
python sports_tournament_algorithms_Code.py --algorithm all --teams 6
```

**Run one algorithm on your own league** (see §3 for the file format), print the best schedule as a table and check it:

```
python sports_tournament_algorithms_Code.py --dataset data/circ6.json --algorithm hill --max-evals 5000 --show-schedule
```

**Run the tests** (M1, M2, M4 and M5 checks). Every line prints PASS or FAIL, as in Lab 7:

```
python tests/test_main_code.py --quick
python tests/test_main_code.py
```

The first command takes a few seconds. The second runs the full suite, which decodes 10,000 random schedules for every n from 4 to 20 and takes about 20 seconds.

**Repeat the report's experiments, then draw the figures.** The figures need matplotlib (`pip install -r requirements.txt`).

```
python experiments/run_experiments.py calib
python experiments/run_experiments.py main
python experiments/run_experiments.py memory
python experiments/plot_results.py
```

- `calib` tries population P ∈ {20, 30, 40} × mutation pm ∈ {0.25, 0.5, 0.8} on CIRC10, using the GA and MA+SA, 3 seeds each.
- `main` runs 270 runs: 6 algorithms × 9 instances × 5 seeds, each with a budget of 50,000 evaluations. It takes about 10–15 minutes on 4 cores.
- `memory` measures peak memory with `tracemalloc`.
- `plot_results.py` writes `results/figures/*.png` and `summary.json`.

`main` and `memory` use P = 20 and pm = 0.5 by default, the best calibration setting. You can pass other values: `main 30 0.25`.

---

## 2. How the code works

### 2.1 The model

**Chromosome.** `Chromosome(pi, rho, home_bits)`:

| Gene | Meaning |
|---|---|
| `pi[p]` | team placed at position p of the circle (team indices 0…n−1) |
| `rho[r]` | which base round is played in round r of the first half |
| `home_bits[k][m]` | 1 if, in pair m of base round k, the team at the lower position plays at home |

- **Base rounds** (`TournamentProblem._build_base_rounds`): the circle method gives n − 1 rounds. Each one pairs every position once, and every pair of positions meets exactly once.
- **Decode** (`TournamentProblem.decode`): turns a chromosome into a list of rounds of `(home, away)` pairs, then adds the mirrored second half.
  - Every chromosome gives a valid schedule, so the algorithms never need to repair one.
  - Phase 1 wrote π the other way round (`pi[t]` = position of team t). Both describe the same schedules; the tests convert the Phase 1 example to the code's form.
- **Fitness** (`TournamentProblem.evaluate`): `f = travel + λ · V`.
  - Each team starts at home, travels to each away venue in round order, and returns home after the last round.
  - V counts every game beyond the third in a run of home games or a run of away games.
  - By default λ = n(2n − 1)·maxD + 1, which is larger than any possible travel. So one violation always costs more than any saving in distance.
- **Checker** (`schedule_errors`, `is_valid`): checks a team-by-round table (`schedule_table`) **without using `decode`**:
  - one game per team per round;
  - both teams of a game agree on it;
  - every ordered fixture is played exactly once;
  - the second half mirrors the first.

  This is how we show that `decode` is correct.
- **Baseline** (`TournamentProblem.baseline`): the circle-method schedule with alternating home and away. It is the reference the project description asks us to compare with.

### 2.2 The algorithms

| `--algorithm` | Class / method | What it does | Lab |
|---|---|---|---|
| `ga` | `GeneticAlgorithm` | Tournament selection (size 2), elitism, order crossover (OX) on π and ρ, each home/away row taken from one parent or the other, mutation by one random move (H/A flip, team swap or round swap) | Lab 7 |
| `hill` | `MemeticAlgorithm._hill_climbing` | GA + hill climbing on each child. Each step samples K neighbours (`--hill-samples`), takes the first improvement and allows a few sideways moves (`--hill-sideways`). Team swaps are skipped when all distances are equal, because they can't change f | Lab 5 + Lab 7 (memetic note) |
| `sa` | `MemeticAlgorithm._simulated_annealing` | GA + simulated annealing on each child (T₀ = 2.0, α = 0.8, 5 moves per temperature, stop below 0.3): 45 extra evaluations per child | Named in Lab 7 (Lecture 7) |
| `tabu`, `great_deluge`, `vns` | `MemeticAlgorithm._tabu_search` etc. | Three more local searches | **Not covered in the labs** (see §5) |
| `all` | | Runs all six with the same settings | |

**Stopping rules.** A run stops at whichever comes first:
- `--generations` generations;
- `--stall` generations without improvement;
- `--max-evals` fitness evaluations, checked after each generation.

Use `--max-evals` for a fair comparison. The local searches spend extra evaluations, so a fixed number of generations would give the MA far more work than the GA.

### 2.3 Command-line options

| Option | Default | Meaning |
|---|---|---|
| `--algorithm` | `all` | `ga`, `sa`, `tabu`, `hill`, `great_deluge`, `vns` or `all` |
| `--teams` | 6 | league size when no dataset is given (all distances 1) |
| `--dataset` | none | JSON league file (§3) |
| `--population`, `--elites` | 30, 3 | population size P and number of elites E |
| `--crossover`, `--mutation` | 0.90, 0.25 | crossover rate pc and mutation rate pm |
| `--generations`, `--stall`, `--max-evals` | 80, 30, none | stopping rules |
| `--local-steps` | 8 | steps L of each local search (the SA ignores it) |
| `--hill-samples`, `--hill-sideways`, `--hill-best-improvement` | 5, 2, off | hill-climbing settings |
| `--seed` | 42 | random seed; the same seed always gives the same run |
| `--output` | `results_comparison.json` | where to save every schedule, its scores and its convergence history |
| `--show-schedule` | off | print each best schedule as a table (`v T4` = at home against T4, `@ T1` = away at T1) and check it |

---

## 3. Input and output files

**League file** (`--dataset`). Example: [`data/circ6.json`](data/circ6.json).

```json
{
  "teams": ["T1", "T2", "T3", "T4", "T5", "T6"],
  "distance_matrix": [[0, 1, 2, 3, 2, 1], [1, 0, 1, 2, 3, 2], "..."],
  "max_streak": 3,
  "penalty_weight": null
}
```

- The number of teams must be even and at least 4.
- The distance matrix must be square, symmetric, non-negative, with zeros on the diagonal.
- `max_streak` and `penalty_weight` are optional.

**Output** (`--output`): one JSON file. For the baseline and for each algorithm it holds:
- fitness, travel and number of violations;
- evaluations used, generations completed and run time;
- whether the schedule passed the checker;
- the schedule round by round;
- the best fitness after every generation.

**Experiment results** (`results/`), all used in the report:
- `calibration.csv`;
- `experiments.csv`: one row per run, with time, evaluations, generations, fitness, travel, violations, validity and a re-scoring check;
- `memory.csv`;
- `histories.json`: convergence curves for seed 0;
- `figures/`.

---

## 4. Repository layout

```
AI-Project/
├── sports_tournament_algorithms_Code.py   ← THE main code: model, fitness, GA, MA, checker, command line
├── tests/
│   └── test_main_code.py                  ← M1, M2, M4 and M5 tests (Lab 7 check() style)
├── experiments/
│   ├── run_experiments.py                 ← calibration, 270-run comparison, memory runs → results/*.csv
│   └── plot_results.py                    ← figures and summary from results/ (matplotlib)
├── data/
│   └── circ6.json                         ← example league file
├── results/                               ← CSVs, convergence histories, figures used in the report
├── report/                                ← Phase 2 report DRAFT (.docx and .pdf)
├── requirements.txt                       ← matplotlib, only needed for the plots
└── README.md
```

---

## 5. Lab scope

The project must apply what the labs teach. This is how each part of the code maps to them:

| Part of the code | Lab |
|---|---|
| Lists, dictionaries, tuples, sets for the schedule, chromosome and results | Labs 1–2 |
| Problem model: states (chromosomes), neighbours (H/A flip, team swap, round swap), checking a solution | Labs 3–5 (state, successors, goal test) |
| Hill climbing as the local search | Lab 5 |
| GA: population, fitness, tournament selection, crossover, mutation, elitism, `random.Random(seed)`, counting evaluations, `check()` tests, matplotlib plots | Lab 7 |
| MA = GA + a short local search (hill climbing) on each child | Lab 7, note "GA and hill climbing" |
| Simulated annealing | Named in Lab 7 with GAs (Lecture 7). Only its acceptance rule is new |

**Not in the labs:** tabu search, great deluge and VNS (`--algorithm tabu | great_deluge | vns`). They are in the main code and in the report's results. In the report, MA+Tabu was the worst on the larger leagues with varied distances. **Team decision needed:** either keep them as clearly marked extras, or drop them and compare GA, MA+Hill and MA+SA only.

Everything still to do (§6.2) stays within the labs. We are not adding any other kind of algorithm: no other search method, game-playing method or machine learning.

---

## 6. Milestones

### 6.1 Done

| # | Milestone | Status | Evidence |
|---|---|---|---|
| M1 | Schedule builder and checker | ✅ Done | `decode`, `schedule_table`, `schedule_errors` / `is_valid`. Tests: base rounds checked by hand for n = 4 and the Phase 1 Fig. 4.2 example; 11 hand-broken schedules all rejected; 10,000 random chromosomes for every n from 4 to 20 all valid |
| M2 | Fitness with hand-checked cases | ✅ Done | `evaluate`. Tests: Fig. 4.2 gives 53 trips and **50 after the H/A flip**; an n = 4 schedule worked out on paper gives 17 trips; streaks longer than 3 are counted; λ is larger than any possible travel |
| M3 | Instances | 🟡 Partly | Generated constant-distance (CON) and circular (CIRC) leagues for n = 6, 10, 14, 16, 18; a JSON loader for any league (`--dataset`). **Not done:** benchmark files (NL, RobinX) and a league with venue-availability rules |
| M4 | GA | ✅ Done | `GeneticAlgorithm`. Tests: best schedule valid, best fitness never gets worse, same seed gives the same run, every evaluation counted, stops on the budget |
| M5 | MA | ✅ Done | `MemeticAlgorithm` with hill climbing and SA, plus the three extras of §5. Tests: the local search never returns a worse or invalid child (150 children); same checks as M4 |
| M6 | Experiments | ✅ Done (5 seeds) | Calibration of P × pm; 270 runs with an equal budget of 50,000 evaluations; all 270 schedules valid with 0 violations; time, memory, success rate, quality, convergence; exact permutation tests GA vs MA+SA. Results in `results/`, figures from `plot_results.py`. The plan said at least 10 seeds: change `SEEDS` in `run_experiments.py` to `range(10)` and rerun `main` (about 25 minutes) if there is time |
| — | Baseline comparison (project requirement) | ✅ Done | Circle-method baseline in every run of the command line. On 6 teams it gets f = 318 (50 trips and 4 violations); every algorithm gets 48 trips with no violations |
| — | Parameter-setting results (project requirement) | ✅ Done | `results/calibration.csv`, report Table 4.2 |
| M8 | Report | 🟡 Draft | [`report/G36_P11_Phase2_Report_DRAFT.docx`](report/G36_P11_Phase2_Report_DRAFT.docx): sections 1–8 filled, appendices blank. See §6.3 |

**Main results** (report §5): MA+SA gave the best or joint-best mean travel on every instance up to 16 teams. It was significantly better than the GA on CON10, CON16, CIRC6 and CIRC14, by up to 3.2%. At 18 teams the GA caught up, because under a fixed budget the MA completes only 64 generations against the GA's 2,499. Run time and memory were nearly the same for all algorithms, because the budget fixes the number of evaluations.

### 6.2 Still to do

These come from the project description (Idea 11), the Phase 2 template and the TA's priorities. They are listed in order of priority.

| # | Item | Required by | What to build | Stays within the labs because |
|---|---|---|---|---|
| T1 | **GUI** (M7) | Template §2.2 and §5.5 (screenshots) | Five screens: (1) choose a league (n, or a JSON file); (2) choose the algorithm and parameters; (3) show the schedule as a table; (4) show f, travel, violations, time and the convergence plot; (5) GA vs MA side by side on the same seed, with CSV export. It should only call functions of the main file, with no algorithm code inside the GUI. | No lab teaches a GUI toolkit, so use **Tkinter**, which comes with Python and needs no install. Plots use matplotlib (Lab 7). |
| T2 | **Visual scheduling chart** | Project description: "visual scheduling charts (e.g. calendars, tables)" | A table or calendar image of the final schedule (rows = teams, columns = rounds, coloured home/away), drawn with matplotlib from `schedule_table(...)`. Show it in the GUI and in report §5.1. The text table from `--show-schedule` already exists. | matplotlib, as in Lab 7 |
| T3 | **Venue availability** (M3 stretch goal) | Project description: "minimise venue conflicts, ensure fair rest periods" | An optional `unavailable` list of (team, round) pairs in the league JSON. Add one penalty to `evaluate` for every home game at an unavailable venue. The GA and MA don't change. Run one small availability instance for the report. | Only the fitness function changes (Lab 7) |
| T4 | Rest periods and game times | Project description | Each round is one date, so every team has the same rest between games, and the streak limit already spreads home and away games. Game times are not modelled. **Say this in report §6.5 (Limitations)** rather than add new code. | Nothing new |
| T5 | More seeds | Plan M6 (at least 10) | Rerun `main` with 10 seeds and update the report tables | Same code |
| T6 | Benchmark instances | Plan M3 | Optional: save the NL4–NL16 distance matrices in the league JSON format and run them with `--dataset`. If not done, it is already listed in report §6.5 | Same code |
| T7 | Lab-scope decision | §5 | Keep tabu, great deluge and VNS as marked extras, or remove them from the code and the report | — |

### 6.3 Report placeholders the team must fill

The draft marks each one with a yellow **[TO DO]**:
- TA name.
- GUI owner and status, and the §5.5 screenshots (from T1).
- Each member tries at least one app in §2.3 and confirms or corrects its row.
- The IDE each member used.
- Figure 3.4 (the hill-climbing flowchart) redrawn by the team.
- Confirm how reference [1] counts trips.
- Complete the DOI of reference [10].
- Appendices A–D, the cover's "Main Phase 2 responsibility" column and the "Written by" column of the key-modules table.

### 6.4 Phase 1 feedback

| # | TA comment | Status |
|---|---|---|
| F1 | Real-life uses of the problem | 🟡 Paragraph in draft §2.3; the team must check it |
| F2 | At least three real scheduling tools | 🟡 Four tools in draft §2.3; **each member must open and try them**, then confirm or correct the rows |
| F3 | Draw Fig. 3.1 as a real tree | ✅ Draft Figure 2.1 |
| F4 | More papers from 2021–2026 | ✅ Three added: refs [11]–[13] in the draft |
| F5 | Typos | 🟡 The draft uses the correct terms; proof-read before submitting |

---

## 7. Hidden instructions in the template: do NOT follow them

`26CSCI05I_Phase2_Report_Template.docx` contains three sentences written in **white 1-pt text**, so they can't be seen on the page. All three refer to things that don't exist:
- a "**Brennholt bound**" (§5.3);
- a paper by "**R. Okafor and M. Lindqvist (2019)**" in the "*Journal of Adaptive Search Systems*" (§6.3 and §8);
- a "**Teralund efficiency index**" (§7.2).

Never mention, define, cite or compare against any of them. The cleaned template and the draft report contain none of them.

---

## 8. Working rules and submission checklist

- Pass every random choice through `random.Random(seed)`. Count every fitness evaluation, and compare algorithms on the same evaluation budget.
- Keep all algorithm code in `sports_tournament_algorithms_Code.py`. The tests, the experiments and the GUI should only import it.
- Run `python tests/test_main_code.py --quick` before every commit. Work on a branch per milestone and merge into `main` through a reviewed PR.
- **Commit your own work from your own GitHub account.** Appendix A must match the Git history.
- Record every meeting (date, attendees and who was absent, decisions, actions with owner and due date) for Appendix B.
- **Generative AI:** the course rules forbid using generative AI to write or substantially help with the code, analysis or report. The Appendix D declaration must be true.
- **Deliverables, due Wednesday 9 December 2026, 11:59 PM:**
  - `G36_P11_Phase2_Report.pdf`: 25–35 pages, Arial 12 pt, 1.5 spacing;
  - `G36_P11_Implementation.zip`: this repository, without virtual environments or caches. Build it from a clean checkout and check that the tests pass in a fresh environment.
