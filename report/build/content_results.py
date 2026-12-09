"""Results-dependent report text: sections 1, 5, 6, 7 (filled after the experiments)."""
import csv
import json
import statistics as st
from collections import defaultdict

from docxgen import para, h1, h2, h3, bullets, table, code_block

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
BUILD = ROOT / "report" / "build"
FIG = str(ROOT / "report" / "figures") + "/"
CHARTS = str(ROOT / "results" / "figures") + "/"
RES = str(ROOT / "results" / "csv") + "/"
DATA = str(BUILD / "data") + "/"


def calibration():
    rows = list(csv.DictReader(open(RES + "calibration.csv", encoding="utf-8")))
    groups = defaultdict(list)
    for r in rows:
        groups[(int(r["population"]), float(r["mutation"]))].append(float(r["fitness"]))
    ranked = sorted(((p, m, st.mean(v)) for (p, m), v in groups.items()), key=lambda t: t[2])
    return ranked


def environment():
    return {
        "cpu": "Intel Core i5-12400F (6 cores, 12 threads); 31.8 GB RAM",
        "os": "Microsoft Windows 11 Pro, build 10.0.26300, 64-bit",
        "python": "Python 3.13.7 (64-bit, CPython)",
        "libs": "Algorithms and experiments: Python standard library only (random, math, time, json, "
                "dataclasses, argparse, multiprocessing, tracemalloc, csv, statistics). Charts: "
                "matplotlib 3.11.2 [22]. GUI: Streamlit 1.68.0 [23].",
    }


ALGS = ["ga", "sa", "tabu", "hill", "great_deluge", "vns"]
LABEL = {"ga": "GA", "sa": "MA+SA", "tabu": "MA+Tabu", "hill": "MA+Hill",
         "great_deluge": "MA+Great deluge", "vns": "MA+VNS"}
SIZES = [6, 10, 14, 18]


def S():
    return json.load(open(CHARTS + "summary.json", encoding="utf-8"))


def g(family, n, alg):
    return S()[f"{family}|{n}|{alg}"]


def fmt(v, d=1):
    return f"{v:,.{d}f}"


def comparison_table(family, caption):
    rows = []
    for n in SIZES:
        for a in ALGS:
            s = g(family, n, a)
            rows.append([LABEL[a], f"{family}{n}", fmt(s["time_mean"], 0), fmt(s["time_sd"], 0),
                         f"{s['mem_mb']:.2f}", f"{s['success']:.0f}",
                         f"{fmt(s['travel_mean'])} ± {fmt(s['travel_sd'])} (best {fmt(s['travel_best'], 0)})"
                         + ("" if s["viol_mean"] == 0 else f"; {s['viol_mean']:.1f} viol.")])
    return table(["Algorithm", "Problem size", "Mean time (ms)", "Std. dev.", "Memory (MB)",
                  "Success rate (%)", "Solution quality: travel, mean ± sd (best)"],
                 rows, [1800, 1000, 1000, 900, 950, 1000, 2376], size=17, caption=caption)


def section1():
    x = [h1("1. Executive Summary", page_break=True)]
    x.append(para(
        "**Project.** Sports Scheduler builds the fixture list of a mirrored double round-robin league "
        "for n teams and minimises the total distance the teams travel, with no team playing more than "
        "three home or three away games in a row. This is a version of the Travelling Tournament "
        "Problem, which is NP-hard [3], [13]."))
    x.append(para(
        "**What we built.** A schedule model in which every chromosome decodes to a valid double "
        "round-robin, so no repair is needed; a fitness function (travel distance plus a large penalty "
        "per streak violation) that reproduces the hand-worked Phase 1 example; an independent "
        "validator; the Genetic Algorithm (GA) and the Memetic Algorithm with simulated annealing "
        "(MA+SA) designed in Phase 1; four more MA variants (tabu search, improved hill climbing, great "
        "deluge, variable neighbourhood search); optional venue-availability rules; a coloured schedule "
        "chart; a command-line interface; a Streamlit GUI with five tabs; and an experiment harness."))
    x.append(para(
        "**How we tested.** All six algorithms ran on nine generated instances (constant distance "
        "CON6–CON18 plus CON16, and circular distance CIRC6–CIRC18), on the seven NL benchmark leagues "
        "NL4–NL16 and on a 10-team league with unavailable venues (AV10), 10 seeds each, with the same "
        "stopping rule: 50,000 fitness evaluations. That is 1,020 runs on one machine."))
    x.append(para(
        "**Main results.** All 1,020 best schedules passed the independent validator and none had a "
        "streak violation. With an equal budget, all algorithms took almost the same time "
        "(1.9–2.4 s at n = 6 and 19.3–20.0 s at n = 18) and used under 0.5 MB. MA+SA "
        "gave the lowest (or joint lowest) mean travel on 8 of the 9 generated instances, and was "
        "significantly better than the GA (exact permutation test, p < 0.05) on CON10, CON14, CON16, "
        "CIRC6 and CIRC10, by up to 3.5% (CIRC10: 321.4 against 332.6). At n = 18 the two were level "
        "(no significant difference either way), because under a fixed budget the MA spends 46 "
        "evaluations per child and completes only 64 generations against the GA's 2,499. The choice "
        "of local search matters: MA+Tabu was up to 5.7% worse than the best algorithm on CIRC "
        "instances, worse than the plain GA. With unavailable venues (AV10), only MA+SA met every rule "
        "in all 10 runs. On the NL benchmarks every algorithm found the optimum of NL4 and NL6, but "
        "from NL8 upwards our best schedules were 5–43% above the best published values."))
    x.append(para(
        "**Recommendation.** For small leagues (n ≤ 6) any of the algorithms reaches the same schedule, "
        "so the simple GA is enough. For medium leagues (n = 10 to 16) and for leagues with venue "
        "availability rules use MA+SA. For larger leagues, either keep the GA or give the MA a budget "
        "that grows with n; on our evidence, an MA with a 50,000-evaluation budget is no better than "
        "the GA at n = 18."))
    return "".join(x)


def section5(img):
    s = S()
    x = [h1("5. Results and Analysis"), h2("5.1 Results for Each Algorithm")]
    x.append(para(
        "**How correctness was checked.** Correctness was shown in four independent ways, not assumed:"))
    x.append(bullets([
        "**Validator.** Every best schedule of all 1,020 runs was converted to a team-by-round table and "
        "checked by `schedule_errors` / `is_valid` in the main file, which test the hard rules without "
        "using the decoder: one game "
        "per team per round, both teams agreeing on it, every ordered fixture exactly once and the second "
        "half mirroring the first. All 1,020 passed.",
        "**Tests.** `tests/test_main_code.py` checks the validator on 11 hand-built broken schedules "
        "(all rejected) and decodes 10,000 random chromosomes for each n from 4 to 20 (all valid). It also "
        "checks that every algorithm returns a valid schedule, never lets its best fitness get worse, "
        "repeats exactly with the same seed and counts every evaluation, and that no local search "
        "returns a worse child. It also checks the venue-conflict count on hand-built cases and that "
        "the NL files load correctly (an exhaustive search of NL4 gives its proven optimum, 8,276).",
        "**Hand-checked fitness.** The fitness function reproduces Phase 1 Figure 4.2: the example "
        "chromosome scores 53 trips and, after one H/A flip, 50 trips (λ = 10). A 4-team schedule "
        "worked out on paper scores 17 trips, and the code gives the same.",
        "**Re-scoring.** The fitness reported by each run was recomputed from the returned chromosome "
        "and was identical in all 1,020 runs."]))
    ex = json.load(open(DATA + "example_circ6.json", encoding="utf-8"))
    rows = []
    for t, line in enumerate(ex["S"]):
        rows.append([f"T{t + 1}"] + [("v " if e > 0 else "@ ") + f"T{abs(e)}" for e in line])
    x.append(table(["Team"] + [f"R{r}" for r in range(1, 11)], rows, [726] + [830] * 10, size=18,
                   caption="Table 5.1: Example solution, MA+SA on CIRC6, seed 0 (v Tj = at home against "
                           "Tj, @ Tj = away at Tj). Fitness 72, no streak violations."))
    x.append(para(
        "Table 5.1 can be checked by hand. Team T1 plays at home in R1, travels to T2 (distance 1), "
        "returns home for R3–R5 (1), travels to T6 (1), returns for R7 (1), then plays away at T5, T4 "
        "and T3 (2 + 1 + 1) and returns home (2): 10 in total. Its longest streaks are three home games "
        "(R3–R5) and three away games (R8–R10), both allowed. The six teams travel 10, 14, 12, 12, 12 and "
        "12, which add up to the reported fitness of 72. All six algorithms except the GA reached 72 in "
        "every run on CIRC6; the GA reached it in some runs and averaged 73.6."))
    x.append(para(
        "**Performance of each algorithm.** Table 5.2 shows how each algorithm spends the same budget. "
        "All runs used between 50,000 and 50,291 evaluations, because the budget is checked after each "
        "generation, as planned in Phase 1."))
    per = []
    for a, child, note in [
        ("ga", "1", "Re-scores elites each generation"),
        ("sa", "46 (1 + 45)", "Fixed 45-move annealing per child"),
        ("tabu", "41 (1 + 5 × 8)", "Always uses all 8 steps"),
        ("hill", "≈ 15 on average", "Stops early when stuck"),
        ("great_deluge", "9 (1 + 8)", ""),
        ("vns", "9 (1 + 8)", "")]:
        gens = st.mean(s[f"{f}|{n}|{a}"]["gens_mean"] for f in ("CON", "CIRC") for n in SIZES)
        bestc = sum(1 for f in ("CON", "CIRC") for n in SIZES
                    if s[f"{f}|{n}|{a}"]["fit_mean"] <= min(s[f"{f}|{n}|{b}"]["fit_mean"] for b in ALGS) + 1e-9)
        per.append([LABEL[a], child, fmt(gens, 0), f"{bestc} of 8", note])
    x.append(table(["Algorithm", "Evaluations per child", "Generations in 50,000 evaluations (mean)",
                    "Instances with the lowest mean fitness (ties count)", "Note"],
                   per, [1700, 1700, 1900, 1900, 1826], size=18,
                   caption="Table 5.2: How each algorithm uses the evaluation budget (main instances)."))
    x.append(para(
        "The same picture holds on every instance: all algorithms solve the streak rule completely, "
        "and they differ only in travel distance. The full per-instance numbers are in Tables 5.3 and "
        "5.4."))

    x.append(h2("5.2 Comparative Analysis"))
    x.append(para(
        "All algorithms ran on the same instances, the same machine (Section 4.4) and the same "
        "stopping rule (50,000 evaluations), 10 seeds each. Time is the wall-clock time of one run in "
        "milliseconds; memory is the peak traced by `tracemalloc` [21] in a separate run of the same "
        "algorithm; success means a run ended with no streak violation; quality is the travel distance "
        "of the best schedule (lower is better)."))
    x.append(comparison_table("CON", "Table 5.3: Constant-distance instances (10 runs each)."))
    x.append(comparison_table("CIRC", "Table 5.4: Circular-distance instances (10 runs each)."))
    x.append(img.add(CHARTS + "chart_time.png", 12.5,
                     "Figure 5.1: Mean run time against n for a fixed budget of 50,000 evaluations "
                     "(log scale). The six lines almost overlap."))
    x.append(img.add(CHARTS + "chart_quality.png", 14.0,
                     "Figure 5.2: Solution quality: mean fitness as a percentage above the best algorithm "
                     "on each instance (0% = best)."))
    x.append(img.add(CHARTS + "chart_convergence.png", 15.0,
                     "Figure 5.3: Convergence on the two largest instances, seed 0. Top: the whole run "
                     "(log scale); bottom: the last 35,000 evaluations. In CIRC18 the MA+Tabu run kept "
                     "one streak violation until about 42,000 evaluations, so its line is above the "
                     "bottom panel until then."))
    ex2 = json.load(open(DATA + "extra.json", encoding="utf-8"))
    trows = []
    for name, ga, sa, p in ex2["tests"]:
        d = ga - sa
        trows.append([name, fmt(ga), fmt(sa), ("0.0" if d == 0 else f"{fmt(d)} ({100 * d / sa:.1f}%)").replace("-", "−"),
                      "< 0.001" if p < 0.001 else f"{p:.3f}"])
    x.append(table(["Instance", "GA mean travel", "MA+SA mean travel", "Difference", "Exact permutation p"],
                   trows, [1600, 1800, 1900, 1900, 1826], size=18,
                   caption="Table 5.5: GA against MA+SA, 10 runs each. Difference = GA − MA+SA (positive: MA+SA "
                           "better). p is the two-sided exact permutation test over all 184,756 splits of the 20 runs."))
    x.append(para(
        "**What the tables and graphs show.** (1) **Time** is set by the budget, not by the algorithm: "
        "for a given n the six run times differ by at most 26% at n = 6 and 4% at n = 18 (Figure 5.1), because one fitness "
        "evaluation dominates the cost and every algorithm makes the same number. The GA is the slowest "
        "(2.3–2.4 s against 1.9–2.1 s at n = 6) because it does the most selection and crossover "
        "per evaluation. (2) **Feasibility** is never a problem: the success rate is 100% everywhere. "
        "(3) **Quality** separates the algorithms. MA+SA is the best or joint best on every instance "
        "except CON18, where it is 0.4% behind the GA. The GA is 3.2% (CON10) and 3.5% (CIRC10) above "
        "MA+SA at n = 10. MA+Tabu is the worst case on CIRC14 and CIRC18 (5.1% and 5.7% above the best), "
        "and MA+Great deluge on CIRC10 (4.3%). Table 5.5 shows that MA+SA is significantly better than "
        "the GA (p < 0.05) on five instances, CON10, CON14, CON16, CIRC6 and CIRC10; these are nine "
        "separate tests, and with a Bonferroni correction (p < 0.0056) only CON10 and CIRC6 remain "
        "significant. (4) **Memory** is "
        "small for all algorithms (0.04–0.16 MB), except MA+Tabu, whose tabu list of whole chromosomes "
        "reaches 0.48 MB on CON18 (memory columns of Tables 5.3 and 5.4; peak traced in separate 5,000-evaluation runs). (5) **Convergence** (Figure 5.3): MA+SA improves more "
        "slowly at the start, because each child costs 46 evaluations, but keeps improving to the end of "
        "the budget, while the GA levels off earlier on CON18."))
    x.append(para(
        "**Which algorithm for which situation.** For n ≤ 6 any algorithm is fine. For n = 10 to 16, "
        "MA+SA gives the best schedules for the same time. At n = 18 with this budget the GA is as good "
        "as MA+SA. MA+Tabu and MA+Great deluge should be avoided when the distances vary."))

    x.append(h3("5.2.1 NL benchmark leagues"))
    x.append(para(
        "Table 5.6 compares the best schedule of each algorithm over 10 runs with the best mirrored "
        "travel reported in the literature, as listed in the \"Best UB literature\" column of the RobinX "
        "repository [24] (for NL4–NL8 it is the proven optimum). For NL10 and NL12 the repository's own "
        "validated best (\"Best UB\") is higher, 69,517 and 126,966. Every run was valid with no streak "
        "violation."))
    nlrows = []
    for n in range(4, 17, 2):
        e = ex2["nl"][str(n)]
        bk = e["best_known"]
        cells = []
        for a in ["ga", "sa", "hill", "vns"]:
            b = e["algs"][a]["best"]
            cells.append(f"{fmt(b, 0)} ({100 * (b - bk) / bk:+.1f}%)".replace("+0.0%", "0.0%"))
        nlrows.append([f"NL{n}", fmt(bk, 0)] + cells)
    x.append(table(["Instance", "Best known (literature)", "GA best", "MA+SA best", "MA+Hill best", "MA+VNS best"],
                   nlrows, [1100, 1600, 1580, 1580, 1580, 1586], size=17,
                   caption="Table 5.6: NL benchmarks, best travel of 10 runs (50,000 evaluations each) and "
                           "the gap to the best known value. MA+Tabu and MA+Great deluge are in "
                           "results/nl_benchmarks.csv."))
    x.append(para(
        "All six algorithms found the optimum of NL4 and NL6. From NL8 upwards the gap grows quickly, to "
        "32–43% at n = 14 and 16; MA+SA has the lowest mean on NL8–NL14 and MA+VNS on NL16. We see three "
        "likely reasons, which we could not separate: (1) the published values come from specialised "
        "methods with far longer runs; (2) the SA temperature (T₀ = 2.0) is in distance units, so on NL, "
        "where one move changes the travel by hundreds of kilometres, the SA behaves like hill climbing; "
        "(3) every chromosome decodes to a circle-method schedule, which covers all schedules for n = 4 "
        "and 6 but may exclude the optimum for n ≥ 8."))

    x.append(h3("5.2.2 League with unavailable venues (AV10)"))
    x.append(para(
        "On AV10 a run succeeds only if its best schedule has no streak violation and no venue "
        "conflict (no home game in a round in which the team's venue is unavailable). The circle-method "
        "baseline has 16 streak violations and 12 venue conflicts. Mean fitness is not shown, because the "
        "penalty λ = 951 per conflict dominates it."))
    avrows = []
    for a in ALGS:
        e = ex2["av"][a]
        avrows.append([LABEL[a], f"{e['feasible']} of 10", f"{e['conflicts_mean']:.1f} (max {e['conflicts_max']})",
                       "—" if e["feasible_travel_mean"] is None else fmt(e["feasible_travel_mean"]),
                       "—" if e["feasible_travel_best"] is None else fmt(e["feasible_travel_best"], 0),
                       fmt(e["time"] / 1000, 1)])
    x.append(table(["Algorithm", "Runs meeting every rule", "Venue conflicts, mean (max)",
                    "Travel of successful runs, mean", "Best travel", "Mean time (s)"],
                   avrows, [1700, 1500, 1600, 1700, 1100, 1426], size=18,
                   caption="Table 5.7: AV10 (10 teams, each venue unavailable in 2 of 18 rounds), 10 runs of "
                           "50,000 evaluations each."))
    x.append(para(
        "MA+SA met every rule in all 10 runs, with the lowest mean travel (363.0); the GA failed in 3 runs "
        "and the other MA variants in 5 to 8. Removing a conflict means flipping a venue, which often "
        "lengthens a home or away run; a likely reason is that the SA accepts this temporary worsening "
        "and repairs it later, while the other local searches keep only moves that are not worse. "
        "Figure 5.4 shows the MA+SA schedule of seed 0."))
    x.append(img.add(FIG + "schedule_sa.png", 15.0,
                     "Figure 5.4: MA+SA schedule for AV10, seed 0, 20,000 evaluations (travel 366, no streak "
                     "violation, no venue conflict). Blue = home (the cell names the visitor), orange = "
                     "away (the cell names the host); hatched cells are rounds in which the team's own venue "
                     "is unavailable, and in each of them the team plays away."))

    x.append(h2("5.3 Complexity Analysis"))
    x.append(para(
        "Let n be the number of teams, R = 2(n − 1) the number of rounds, P the population size, G the "
        "number of generations, L_{c} the evaluations spent on one child (1 for the GA, 46 for MA+SA, 41 "
        "for MA+Tabu, 9 for great deluge and VNS, about 15 for hill climbing) and E_{max} the budget. One "
        "evaluation costs O(n³) in this code (Algorithm 3.1, line 20); decoding costs O(n²)."))
    x.append(table(
        ["Algorithm", "Theoretical time", "Theoretical space", "Measured growth (from your graph)", "Do they agree? Why?"],
        [["One fitness evaluation", "O(n³)", "O(n²) (the decoded schedule)",
          "Time per evaluation from n = 6 to 60: local exponent 2.0 → 2.6, about n^{2.3} overall (0.028 ms → 5.5 ms)",
          "Partly. The n³ term (linear search for a team in each round) only dominates at large n; for n ≤ 18 the O(n²) loops and Python overheads dominate, so the exponent rises towards 3 as n grows"],
         ["GA", "O(G·P·n³) in general; O(E_{max}·n³) with a fixed budget", "O(P·n²) for the population",
          "Run time at a fixed budget ≈ n^{1.9} for n = 6 to 18 (2.4 s → 20.0 s); memory 0.07 → 0.16 MB",
          "Yes for time, given the per-evaluation exponent above. Memory grows more slowly than n² because fixed Python overheads dominate at these sizes"],
         ["MA+SA", "O(G·P·L_{c}·n³), i.e. O(E_{max}·n³) with a fixed budget", "O(P·n²) + O(n²) for the search",
          "≈ n^{2.1} (1.9 s → 19.4 s); memory 0.05 → 0.15 MB",
          "Yes. Per generation the MA costs L_{c} = 46 times the GA (Phase 1 expected 1 + L), so it completes 64 generations instead of 2,499"],
         ["MA+Hill, MA+Great deluge, MA+VNS", "O(E_{max}·n³)", "O(P·n²)",
          "≈ n^{2.0} to n^{2.1}; memory as MA+SA",
          "Yes, same reasoning; they differ only in how the budget is split between generations and local moves"],
         ["MA+Tabu", "O(E_{max}·n³)", "O(P·n²) + O(t·n²) for a tabu list of t chromosomes",
          "≈ n^{2.0}; memory 0.20 → 0.48 MB on CON",
          "Yes. The tabu list stores whole chromosomes as tuples, which is why its memory is about three times higher"]],
        [1500, 1700, 1500, 2200, 2126], size=17))

    x.append(h2("5.4 Scalability"))
    x.append(para(
        "With a fixed budget of 50,000 evaluations, one run takes about 2 s at n = 6, 5.5 s at n = 10, 11 s "
        "at n = 14 and 20 s at n = 18. Timing single evaluations up to n = 60 (5.5 ms each) gives about "
        "31 s per run at n = 24, 99 s at n = 40 and 277 s at n = 60. For interactive use in a GUI "
        "(under about 30 s per run) the current code is practical up to about n = 24; for offline "
        "planning it remains usable at n = 40 to 60. Memory is not a limit at any of these sizes."))
    x.append(para(
        "Quality scales less well than time: a fixed budget means fewer evaluations per fixture as n "
        "grows (50,000 for 30 fixtures at n = 6 but 306 at n = 18), so the curves at n = 18 are still "
        "going down when the budget ends (Figure 5.3). This hurts the MA variants with expensive local "
        "search most. The best way to scale further is a cheaper evaluation: recomputing only the two "
        "teams affected by an H/A flip would make a local move O(n) instead of O(n³) (Section 7.1)."))

    x.append(h2("5.5 GUI and User Experience"))
    GS = str(ROOT / "report" / "figures" / "gui") + "/"
    x.append(para(
        "The GUI is a Streamlit [23] web app (`streamlit run gui/app.py`) with five tabs. It only calls "
        "functions of the main file, so it gives the same result as the command line for the same "
        "settings. A status strip at the top shows the chosen league, algorithm and last result; every tab "
        "uses the same cards and one calm colour palette. The screenshots are of a real session on AV10 "
        "(20,000 evaluations, seed 0)."))
    x.append(img.add(FIG + "gui/pair_league_algorithm.png", 16.5,
                     "Figure 5.5: Left, tab 1 (League): the league is generated, picked from `data/` or "
                     "uploaded as JSON, then checked; its size, λ, distance matrix and unavailable venues are shown. "
                     "Right, tab 2 (Algorithm): every parameter of Table 4.3 in three cards (GA, stopping rules, "
                     "local search); invalid settings are reported before a run."))
    x.append(img.add(FIG + "gui/pair_run.png", 16.5,
                     "Figure 5.6: Tab 3 (Run and results). Left: the checker's verdict, the scores against "
                     "the baseline and the schedule chart. Right, further down: the convergence plot next to "
                     "the run details."))
    x.append(img.add(FIG + "gui/pair_compare.png", 16.5,
                     "Figure 5.7: Tab 4 (Compare): GA, MA+SA and MA+Hill on the same league, seed and budget. "
                     "Right: the convergence overlay and one schedule chart per algorithm; MA+Hill ends with "
                     "one venue conflict (T4 at home in R14, red border)."))
    x.append(para(
        "Tab 5 (Export) offers five downloads: the schedule as CSV (one row per game, flagging a home "
        "game at an unavailable venue), its results and chart, and the comparison results and "
        "schedules. The command line offers the same functions (`--algorithm all`, `--show-schedule`, "
        "`--chart-dir`, `--output`)."))
    x.append(para(
        "**Testing the GUI.** `tests/test_gui.py` drives the app with Streamlit's AppTest (a run, a "
        "comparison, the AV10 file, the five downloads) and rebuilds the schedule from the exported CSV "
        "to check it with `is_valid`; all 12 checks pass."))
    return "".join(x)


def section6(img):
    x = [h1("6. Discussion"), h2("6.1 Interpretation of Results")]
    x.append(para(
        "**Local search helps, but only if it is cheap enough for the budget.** On medium instances "
        "MA+SA beats the GA because a short annealing run moves each child to a nearby local optimum "
        "before selection, so the population is made of good schedules rather than random ones. The "
        "cost is that each child needs 46 evaluations. Up to n = 16 the 64 generations the MA can afford "
        "are enough; at n = 18 they are not, and the GA's 2,499 cheap generations explore more. This "
        "explains why the MA's advantage is clear for n = 10 to 16 (1.3–3.5%, significant on five "
        "instances) and disappears at n = 18, where neither algorithm is significantly better."))
    x.append(para(
        "**Accepting worse moves matters.** MA+SA was at least as good as the MA variants that never accept "
        "worse moves (hill climbing, VNS) on every instance up to n = 16: clearly on CIRC10 and CIRC14 "
        "(by 1.1–4.2%) and slightly on the constant-distance instances (by at most 1.6%), even though "
        "they cost fewer evaluations per child: a little uphill movement lets a child leave a local "
        "optimum created by crossover. On AV10 the effect is stronger (Table 5.7); on NL, where the fixed "
        "SA temperature is tiny compared with the distances, it mostly disappears (Table 5.6)."))
    x.append(para(
        "**Surprises.** Two results surprised the team. First, tabu search, which was expected to be "
        "strong [8], [10], was the worst algorithm on the larger CIRC instances. In our version it always "
        "spends 40 evaluations, moves to the best of only 5 random neighbours even when that is worse, "
        "and so can walk away from good schedules; in the CIRC18 run of seed 0 it kept a streak violation "
        "until about 42,000 evaluations (Figure 5.3). Second, all algorithms took almost the same time: the "
        "Phase 1 expectation that the MA is (1 + L) times slower was true per generation but not per run, "
        "because the budget fixes the number of evaluations."))
    x.append(h2("6.2 Strengths, Weaknesses and Trade-offs"))
    x.append(table(
        ["Algorithm", "Strengths (when it excels)", "Weaknesses (when it struggles)", "Best used when"],
        [["GA", "Simplest; many cheap generations; best mean on CON18 under a fixed budget",
          "3.2–3.5% above MA+SA at n = 10; fails the venue rules in 3 of 10 AV10 runs; wastes 15% of evaluations re-scoring elites",
          "Large leagues with a fixed, small budget, or when simplicity matters"],
         ["MA+SA", "Best or joint best mean on 8 of 9 generated instances; significant gains on 5; never > 0.4% from the best; the only algorithm with all AV10 runs feasible",
          "Slow start (46 evaluations per child); only 64 generations in the budget; temperature in distance units, too low for NL",
          "Small and medium leagues (n ≤ 16), or larger leagues with a budget that grows with n"],
         ["MA+Hill", "Close to MA+SA on constant distances (within 0.6% up to n = 16); cheap (≈ 15 evaluations per child)",
          "Can stop early on a plateau; 4.2% above the best on CIRC14; only 2 of 10 AV10 runs feasible",
          "Constant-distance problems where a cheap local search is wanted"],
         ["MA+Tabu", "Good on constant distances up to n = 16 (within 0.2% of the best)",
          "Worst on CIRC14 and CIRC18 (5.1% and 5.7% above the best); highest memory",
          "Not recommended in its current form"],
         ["MA+Great deluge", "Cheap (9 evaluations per child); fine on CON6 and CIRC6",
          "4.3% above the best on CIRC10 (the worst there); the water level depends on the scale of f",
          "Quick runs on small leagues"],
         ["MA+VNS", "Cheap; second best on CIRC10 and CIRC14 (1.1–2.1% above MA+SA); best mean on NL16",
          "Only one random move per neighbourhood, so weak intensification",
          "Medium leagues with varied distances when time per child must be small"]],
        [1500, 2600, 2600, 2326], size=18))
    x.append(h2("6.3 Comparison with the Phase 1 Literature"))
    x.append(para(
        "**Expectations from Section 2.4.** E1 (the MA beats the GA on larger leagues) was confirmed for "
        "n = 10 to 16 (for example CON14: 275.6 against 279.9, p = 0.014; CON16: 366.2 against 370.9, "
        "p = 0.025) but not at n = 18, where the two were level under our budget. E2 (on small leagues the GA is "
        "already close to the best) was confirmed: on CON6 every algorithm reached 48 trips, and on "
        "CIRC6 the GA was 2.2% above the others. E3 (the MA costs about (1 + L) times the GA per "
        "generation) was confirmed exactly: MA+SA spends 46 = 1 + 45 evaluations per child against the "
        "GA's 1, and completed 64 generations against 2,499."))
    x.append(para(
        "**[1] Rutjanisarakul and Jiarasuksakun.** Their GA reached 348 trips at n = 16 against a lower "
        "bound of 342. Our best CON16 schedule has 359 trips (MA+Hill) and the means are 366.2 (MA+SA) "
        "and 370.9 (GA), 3–7% above [1]. The difference is expected: [1] uses a problem-specific "
        "swapping operator and does not report its number of evaluations or runs, while our budget is "
        "fixed at 50,000 evaluations. The two trip counts measure the same thing: [1] counts every journey "
        "from a team's home city until it returns there after the last game, on a mirrored schedule with "
        "at most three home or away games in a row, as our CON instances do; its values for n = 4 and 6 "
        "(17 and 48 trips) are the same as ours."))
    x.append(para(
        "**[3] Khelifa et al. (2017).** They found the GA converging more slowly for n ≥ 12 without local "
        "search. Our GA was 1.3–2.0% behind MA+SA at n = 14 and 16, which agrees, but it was level at "
        "n = 18, where its many cheap generations offset the slower convergence."))
    x.append(para(
        "**[7] Biajoli and Lorena.** Their GA + simulated annealing MA, with H/A and team-swap moves, "
        "matched the best known value on 6 of 17 instances, with a 1.58% gap on br2003.24. Our MA+SA, "
        "with the same moves, gave the best mean on 8 of 9 generated instances, but on NL8–NL16 it was "
        "5–36% above the best known values (Table 5.6), far behind [7], which used longer runs."))
    x.append(para(
        "**[5] Xiang et al. and [12] Verduin et al.** In [5] a plain randomised local search beat NSGA-II "
        "on 72 of 118 instances; in our study the result depended on the kind of local search, and the "
        "variant with the most local search (tabu) was not the best. [12] showed that random TTP "
        "schedules are almost never valid; with our encoding all 1,020 schedules were valid without repair."))
    x.append(h2("6.4 Challenges and Solutions"))
    x.append(table(
        ["Challenge", "How you solved it", "What you learned"],
        [["The first comparison was unfair: with the generation and stall rule, the GA used 1,560 evaluations and MA+SA 38,532 on the same 6-team league",
          "Added an evaluation budget (`max_evaluations`, `--max-evals`), checked after each generation, and switched the other rules off in the experiments",
          "A comparison is only fair when the cost is counted the same way; generations are not a fair unit"],
         ["The code's π was the inverse of the Phase 1 definition, so the Phase 1 example decoded to a different timetable",
          "Documented the difference and checked that, with π inverted, the code reproduces Phase 1 Figure 4.2 exactly (53 → 50 trips)",
          "Two equivalent encodings can still break hand-checked examples; tests should pin the convention"],
         ["We needed to show schedules are valid without trusting the decoder",
          "Wrote an independent validator with its own tests (10,000 random schedules per n, 11 broken cases)",
          "A checker that shares no code with the generator catches errors the generator cannot see"],
         ["Hill climbing stopped too early and wasted evaluations",
          "Added first improvement, sideways moves and skipping team swaps on constant distances (Section 3.3.1)",
          "A local search must be designed around its evaluation cost, not only its moves"],
         ["1,020 runs of up to 20 s each", "Ran 4 runs in parallel; memory measured separately",
          "Plan the experiment size from a timed pilot run"]],
        [3000, 3200, 2826], size=18))
    x.append(h2("6.5 Limitations"))
    x.append(bullets([
        "**Benchmarks.** On NL8–NL16 we did not test which cause of the gap (Section 5.2.1) matters "
        "most; only one availability league was tested.",
        "**Runs.** 10 seeds per setting show the larger differences (p < 0.05 on 5 of 9 instances), but "
        "with nine tests only two survive a Bonferroni correction; more seeds would be needed to rank "
        "the close algorithms.",
        "**Tuning and budget.** P and pm were calibrated on CIRC10 only; the local-search settings "
        "were not tuned. One budget was used for every n, so larger instances got relatively less "
        "search, and checking it after each generation overshoots it by up to 291 evaluations (0.6%).",
        "**Code and timing.** The GA re-scores its elites every generation, and one evaluation costs "
        "O(n³) instead of O(n²). Runs were made 4 at a time on one PC, so times include some contention.",
        "**Rest periods and game times.** Each round is one date, so every team has the same rest and "
        "the streak limit spreads home and away games; minimum rest days and kick-off times are not "
        "modelled.",
        "**GUI.** Meant for leagues up to about 24 teams (Section 5.4); tested with AppTest and by "
        "hand, not with outside users."]))
    return "".join(x)


def section7():
    x = [h1("7. Future Work and Conclusion"), h2("7.1 Future Work")]
    x.append(bullets([
        "**Faster evaluation.** Recompute only the two teams affected by an H/A flip, making a local "
        "move O(n) instead of O(n³), so the MA can afford many more generations.",
        "**Budgets that grow with n.** Repeat the comparison with E_{max} proportional to the number of "
        "fixtures, to test whether MA+SA keeps its lead at n = 18 and beyond.",
        "**Closing the NL gap.** Scale the SA temperature to the instance, give larger budgets, and test "
        "whether the encoding can reach the best known NL8 schedule (Section 5.2.1).",
        "**Better local searches.** Count elites only once in the GA, use a move-based tabu list, or "
        "apply local search only to the best children.",
        "**Real use.** Add minimum rest days between games ([9]), let organisers fix some games "
        "by hand in the GUI before optimising the rest, and test the GUI with real league organisers."]))
    x.append(h2("7.2 Conclusion"))
    x.append(para(
        "The team implemented the Phase 1 GA and MA on a model in which every chromosome is a valid "
        "mirrored double round-robin, added four more local searches, a Streamlit GUI and a schedule "
        "chart, and compared all six algorithms under one 50,000-evaluation budget on 17 leagues with "
        "10 seeds each. All 1,020 schedules were valid."))
    x.append(para(
        "Local search improves the GA only while the budget allows enough "
        "generations. MA+SA gave the best mean travel on 8 of 9 generated instances, significantly better "
        "than the GA on five (Table 5.5), but at n = 18 the GA was level with it. Only MA+SA met every venue rule in all AV10 runs. On the NL leagues all "
        "algorithms found the optimum for 4 and 6 teams but stayed 5–43% above the best known values "
        "for 8 to 16 teams: sound, but not competitive with specialised TTP methods at this budget."))
    x.append(para(
        "**Final recommendation:** use the GA for small leagues (n ≤ 6) and for large leagues with a "
        "small budget; use MA+SA for n = 10 to 16, for venue availability rules and whenever the budget "
        "can grow with n. Do not use MA+Tabu in its current form."))
    return "".join(x)
