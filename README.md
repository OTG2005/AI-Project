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
python sports_tournament_algorithms_Code.py --dataset data/examples/circ6.json --algorithm hill --max-evals 5000 --show-schedule
```

**Draw the best schedule as a chart** (blue = home, orange = away, red border = home game at an unavailable venue; the GUI uses a softer blue and sand). This needs matplotlib:

```
python sports_tournament_algorithms_Code.py --dataset data/examples/avail10.json --algorithm sa --max-evals 20000 --chart-dir charts
```

**Open the GUI** (Streamlit). Install the packages once, then start it from the repository root; it opens in your browser at http://localhost:8501:

```
pip install -r requirements.txt
streamlit run gui/app.py
```

Or run every test with one command: `python scripts/run_all.py`.

The GUI has five tabs: **1 League** (generate a league, pick an example or NL benchmark file from `data/`, or upload a JSON file), **2 Algorithm** (algorithm and parameters), **3 Run and results** (scores, checker verdict, schedule chart, convergence plot), **4 Compare** (several algorithms on the same league, seed and budget) and **5 Export** (schedule, results and chart as CSV/PNG downloads). It only calls functions of the main file. Screenshots are in [`report/figures/gui/`](report/figures/gui/). To open it without typing commands, see §1.1.

### 1.1 Opening the GUI without the command line

**On your own Windows computer:** after installing Python and the packages once (`pip install -r requirements.txt`), double-click [`run_gui.bat`](run_gui.bat). It starts the GUI and opens it in your browser; close the black window to stop it.

**Online, with Streamlit Community Cloud (free):** the GUI runs on Streamlit's servers and anyone with the link can use it in a browser, with nothing installed.

1. Make sure the version you want to show is pushed to `main` on GitHub.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with the GitHub account that owns the repository, and allow Streamlit to read your repositories.
3. Click **Create app**, then **Deploy a public app from GitHub**, and fill in:
   - Repository: `OTG2005/AI-Project`
   - Branch: `main`
   - Main file path: `gui/app.py`
   - App URL: choose a name, for example `sports-scheduler-g36`
4. Under **Advanced settings**, choose Python **3.13** (the version we tested with). No secrets are needed.
5. Click **Deploy**. Streamlit installs `requirements.txt` and reads the theme from `.streamlit/config.toml`. The first start takes a few minutes; after that the app is at `https://<your-name>.streamlit.app`.

Every push to `main` updates the app automatically. If it fails to start, open **Manage app** (bottom right of the app page) to see the log. A free app goes to sleep after a period without visitors; the next visitor wakes it with one click.

**Run the tests.** Every line prints PASS or FAIL, as in Lab 7:

```
python tests/test_main_code.py --quick
python tests/test_main_code.py
python tests/test_gui.py
```

The first command takes a few seconds. The second runs the full suite, which decodes 10,000 random schedules for every n from 4 to 20 and takes about 20 seconds. The third drives the GUI with Streamlit's `AppTest` (it prints SKIPPED if Streamlit is not installed).

**Repeat the report's experiments, then draw the figures.** The figures need matplotlib (`pip install -r requirements.txt`).

```
python experiments/run_experiments.py calib
python experiments/run_experiments.py main
python experiments/run_experiments.py memory
python experiments/run_experiments.py nl
python experiments/run_experiments.py avail
python experiments/plot_results.py
```

- `calib` tries population P ∈ {20, 30, 40} × mutation pm ∈ {0.25, 0.5, 0.8} on CIRC10, using the GA and MA+SA, 3 seeds each.
- `main` runs 540 runs: 6 algorithms × 9 instances × 10 seeds, each with a budget of 50,000 evaluations. It takes about 25 minutes on 4 cores.
- `memory` measures peak memory with `tracemalloc`.
- `nl` runs the NL4–NL16 benchmark leagues (`data/benchmarks/nl/`): 6 algorithms × 7 leagues × 10 seeds.
- `avail` runs the AV10 league with unavailable venues (`data/examples/avail10.json`): 6 algorithms × 10 seeds.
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
- **Fitness** (`TournamentProblem.evaluate`): `f = travel + λ · (V + C)`.
  - Each team starts at home, travels to each away venue in round order, and returns home after the last round.
  - V counts every game beyond the third in a run of home games or a run of away games.
  - C counts **venue conflicts**: home games in a round in which the team's venue is unavailable (the optional `unavailable` list of the league file). Away games in such a round are fine. C is always 0 when the list is empty.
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
| `--chart-dir` | none | save each best schedule as a colour chart `schedule_<algorithm>.png` in this folder (needs matplotlib) |

---

## 3. Input and output files

**League file** (`--dataset`). Example: [`data/examples/circ6.json`](data/examples/circ6.json).

```json
{
  "teams": ["T1", "T2", "T3", "T4", "T5", "T6"],
  "distance_matrix": [[0, 1, 2, 3, 2, 1], [1, 0, 1, 2, 3, 2], "..."],
  "max_streak": 3,
  "penalty_weight": null,
  "unavailable": [{"team": "T1", "round": 4}, {"team": 6, "round": 1}]
}
```

- The number of teams must be even and at least 4.
- The distance matrix must be square, symmetric, non-negative, with zeros on the diagonal.
- `max_streak`, `penalty_weight` and `unavailable` are optional.
- `unavailable` lists the rounds (1 … 2(n − 1)) in which a team's venue cannot host; `team` is a name from `teams` or a number from 1 to n.
- Other examples: [`data/examples/avail10.json`](data/examples/avail10.json) (10 teams on a circle, each venue unavailable in 2 rounds) and [`data/benchmarks/nl/NL4.json`](data/benchmarks/nl/) … `NL16.json`, the National League benchmark distances from the RobinX repository, with the best known mirrored travel and lower bound stored in each file.

**Output** (`--output`): one JSON file. For the baseline and for each algorithm it holds:
- fitness, travel, number of streak violations and number of venue conflicts;
- evaluations used, generations completed and run time;
- whether the schedule passed the checker;
- the schedule round by round;
- the best fitness after every generation.

**Experiment results** (`results/`), all used in the report:
- `csv/calibration.csv`;
- `csv/experiments.csv`: one row per run, with time, evaluations, generations, fitness, travel, violations, validity and a re-scoring check;
- `csv/memory.csv`;
- `csv/nl_benchmarks.csv` and `csv/availability.csv`: same columns as `experiments.csv`;
- `logs/histories.json`: convergence curves for seed 0; `logs/memory_log.txt`: the log of the memory runs;
- `figures/`: the report's charts and `summary.json`.

---

## 4. Repository layout

```
AI-Project/
├── sports_tournament_algorithms_Code.py   ← THE main code: model, fitness, GA, MA, checker, command line
├── gui/
│   └── app.py                             ← Streamlit GUI (streamlit run gui/app.py); calls only the main file
├── .streamlit/config.toml                 ← the GUI's calm colour theme (read when started from the repo root)
├── run_gui.bat                            ← Windows: double-click to open the GUI in the browser
├── tests/
│   ├── test_main_code.py                  ← M1–M5 tests (Lab 7 check() style)
│   └── test_gui.py                        ← GUI tests with Streamlit's AppTest
├── experiments/
│   ├── run_experiments.py                 ← calibration, 540-run comparison, memory, NL and availability runs → results/csv/
│   └── plot_results.py                    ← figures and summary from results/ (matplotlib)
├── scripts/
│   └── run_all.py                         ← all tests in one command (--experiments: also every experiment and figure)
├── data/
│   ├── examples/                          ← circ6.json (small example), avail10.json (unavailable venues)
│   └── benchmarks/nl/                     ← NL4.json … NL16.json (RobinX benchmark leagues)
├── results/
│   ├── csv/                               ← one row per run for every experiment
│   ├── logs/                              ← convergence histories and the memory-run log
│   └── figures/                           ← the report's charts and summary.json
├── report/
│   ├── G36_P11_Phase2_Report_DRAFT.docx / .pdf
│   ├── drafts/                            ← older or alternative versions of the report
│   ├── figures/                           ← gui/ screenshots, diagrams/, phase1/ figures, schedule chart
│   └── build/                             ← scripts that rebuild the report .docx (see §4.1)
├── requirements.txt                       ← matplotlib and streamlit (not needed for the algorithms or the main tests)
└── README.md
```

### 4.1 Rebuilding the report

`report/build/build_report.py` writes `report/G36_P11_Phase2_Report_DRAFT.docx` from the text in `content_static.py` and `content_results.py`, the figures in `report/figures/` and `results/figures/`, and the numbers in `results/csv/`. It **overwrites** the draft, so any changes made by hand in Word are lost; set `REPORT_OUT_DIR` to build somewhere else. It needs the course's report template unzipped into `report/build/template/`, which git ignores because it is course material. `report_numbers.py` recomputes `data/extra.json` (permutation tests and NL gaps), and `draw_figs.py` redraws the two diagrams. These scripts were written with an AI assistant; see the report's Appendix D.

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
| Venue availability: one more penalty term in the fitness | Lab 7 (fitness function) |
| Schedule chart and convergence plots | matplotlib, Lab 7 |
| GUI | No lab teaches a GUI toolkit. We used **Streamlit**, as the team chose; the GUI holds no algorithm code |

**Not in the labs:** tabu search, great deluge and VNS (`--algorithm tabu | great_deluge | vns`). They are in the main code and in the report's results. In the report, MA+Tabu was the worst on the larger leagues with varied distances. **Team decision needed:** either keep them as clearly marked extras, or drop them and compare GA, MA+Hill and MA+SA only.

The additions of §6.2 stay within the labs: venue availability is one more fitness term, the chart and plots use matplotlib, and the NL leagues are only new input data. No other kind of algorithm was added: no other search method, game-playing method or machine learning.

---

## 6. Milestones

### 6.1 Done

| # | Milestone | Status | Evidence |
|---|---|---|---|
| M1 | Schedule builder and checker | ✅ Done | `decode`, `schedule_table`, `schedule_errors` / `is_valid`. Tests: base rounds checked by hand for n = 4 and the Phase 1 Fig. 4.2 example; 11 hand-broken schedules all rejected; 10,000 random chromosomes for every n from 4 to 20 all valid |
| M2 | Fitness with hand-checked cases | ✅ Done | `evaluate`. Tests: Fig. 4.2 gives 53 trips and **50 after the H/A flip**; an n = 4 schedule worked out on paper gives 17 trips; streaks longer than 3 are counted; λ is larger than any possible travel |
| M3 | Instances | ✅ Done | Generated constant-distance (CON) and circular (CIRC) leagues for n = 6, 10, 14, 16, 18; the NL4–NL16 benchmark leagues (`data/benchmarks/nl/`); a league with unavailable venues (`data/examples/avail10.json`); a JSON loader for any league (`--dataset`) |
| M4 | GA | ✅ Done | `GeneticAlgorithm`. Tests: best schedule valid, best fitness never gets worse, same seed gives the same run, every evaluation counted, stops on the budget |
| M5 | MA | ✅ Done | `MemeticAlgorithm` with hill climbing and SA, plus the three extras of §5. Tests: the local search never returns a worse or invalid child (150 children); same checks as M4 |
| M6 | Experiments | ✅ Done (10 seeds) | Calibration of P × pm; 540 runs on the generated leagues, 420 on NL4–NL16 and 60 on AV10, all with an equal budget of 50,000 evaluations; all 1,020 schedules valid with 0 streak violations; time, memory, success rate, quality, convergence; exact permutation tests GA vs MA+SA (all 184,756 splits of 20 runs). Results in `results/`, figures from `plot_results.py` |
| — | Baseline comparison (project requirement) | ✅ Done | Circle-method baseline in every run of the command line. On 6 teams it gets f = 318 (50 trips and 4 violations); every algorithm gets 48 trips with no violations |
| — | Parameter-setting results (project requirement) | ✅ Done | `results/csv/calibration.csv`, report Table 4.2 |
| M7 | GUI | ✅ Done | Streamlit app `gui/app.py`, five tabs, tested by `tests/test_gui.py` (§6.2 T1) |
| M8 | Report | 🟡 Draft | [`report/G36_P11_Phase2_Report_DRAFT.docx`](report/G36_P11_Phase2_Report_DRAFT.docx) and `.pdf`: sections 1–8 filled with the 10-seed, NL, AV10 and GUI results (body 35 pages), appendices blank. See §6.3 |

**Main results** (report §5, 10 seeds): MA+SA gave the best or joint-best mean travel on 8 of the 9 generated leagues and was significantly better than the GA (p < 0.05) on CON10, CON14, CON16, CIRC6 and CIRC10, by up to 3.5%. At 18 teams the two were level, because under a fixed budget the MA completes only 64 generations against the GA's 2,499. On AV10 only MA+SA met every venue rule in all 10 runs (GA 7 of 10, the other MA variants 2–5 of 10). On the NL benchmarks every algorithm found the optimum of NL4 and NL6, but from NL8 upwards the best schedules were 5–43% above the best known values. Run time and memory were nearly the same for all algorithms, because the budget fixes the number of evaluations.

### 6.2 Added in this round (formerly "still to do")

| # | Item | Required by | What was built | How it was tested |
|---|---|---|---|---|
| T1 | **GUI** (M7) | Template §2.2 and §5.5 | Streamlit app [`gui/app.py`](gui/app.py) with five tabs: League, Algorithm, Run and results, Compare, Export. It calls only the main file. Layout follows the 12 principles of design (cards, status strip, one calm palette in `.streamlit/config.toml`). Screenshots in [`report/figures/gui/`](report/figures/gui/) | `tests/test_gui.py` (12 checks with Streamlit's AppTest: run, compare, example file, five downloads, exported CSV rebuilt and checked); also tried by hand in the browser |
| T2 | **Visual scheduling chart** | Project description | `schedule_chart(problem, chromosome)`: teams × rounds, blue home / orange away, opponent in each cell, red border = venue conflict, hatching = venue unavailable while the team is away, dot = streak too long. In the GUI and with `--chart-dir` | Checked by eye against the text table and the conflicts count; the GUI test renders it |
| T3 | **Venue availability** (M3 stretch goal) | Project description | Optional `unavailable` list in the league file; `f = travel + λ·(V + C)`; venue conflicts shown everywhere (CLI, JSON, GUI, CSV). League [`data/examples/avail10.json`](data/examples/avail10.json) | `test_venue_availability`: hand-computed f for a blocked home game (63) and a blocked away game (no conflict), file parsing, AV10 runs. `avail` experiment: 60 runs |
| T4 | Rest periods and game times | Project description | Not modelled, by design: each round is one date, so every team has the same rest, and the streak limit spreads home and away games. Stated in report §6.5 | — |
| T5 | 10 seeds | Plan M6 | `SEEDS = range(10)`; `main` rerun: 540 runs; report tables and permutation tests redone | All 540 schedules valid, re-scored equal |
| T6 | Benchmark instances (NL4–NL16) | Plan M3 | [`data/benchmarks/nl/`](data/benchmarks/nl/): distances from the RobinX repository with the best known mirrored value and lower bound in each file; `nl` experiment: 420 runs | `test_nl_benchmarks`: sizes and symmetry, and an exhaustive search of NL4 gives the proven optimum 8,276 |

**Still the team's decision:** T7, whether to keep tabu search, great deluge and VNS as marked extras (they are not in the labs, §5) or drop them and compare GA, MA+Hill and MA+SA only.

### 6.3 Report placeholders the team must fill

The draft marks each one with a yellow **[TO DO]**:
- TA name.
- GUI owner (§2.4).
- Each member tries at least one app in §2.3 and confirms or corrects its row.
- The IDE each member used.
- Figure 3.4 (the hill-climbing flowchart) redrawn by the team.
- Appendices A–D, the cover's "Main Phase 2 responsibility" column and the "Written by" column of the key-modules table.

Resolved in this round: reference [1] counts trips the same way we do (from home, back home at the end, mirrored, at most 3 in a row; its n = 4 and 6 values equal ours), and the DOI of [10] is 10.33140/JMTCM.03.03.06.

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
