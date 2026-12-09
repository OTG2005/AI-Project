"""Static report text: sections 2, 3, 4 and 8 (no experimental numbers here)."""
from docxgen import para, h1, h2, h3, bullets, table, code_block

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
BUILD = ROOT / "report" / "build"
FIG = str(ROOT / "report" / "figures") + "/"


def section2(img):
    x = [h1("2. Introduction"), h2("2.1 Problem Statement")]
    x.append(para(
        "Sports Scheduler builds the fixture list of a league in which n teams (n even) play a "
        "mirrored double round-robin over R = 2(n − 1) rounds. Every ordered pair of teams (i, j) is a "
        "fixture in which i hosts j, so there are n(n − 1) fixtures. Two hard rules must hold: every "
        "team plays exactly once in every round, and every ordered fixture is played exactly once. In "
        "the mirrored form, round r + (n − 1) repeats round r with home and away reversed [1], [7]. One "
        "soft rule is added: no team may play more than U = 3 home games or U = 3 away games in a row "
        "[3]. The objective is the travelling-tournament objective: minimise the total distance "
        "travelled by all teams, where each team starts at home, travels to every away venue in round "
        "order, returns home before each home game and returns home after the last round [1], [3]."))
    x.append(para(
        "The problem is hard for two reasons. First, the space is very large: even inside the "
        "valid-by-construction encoding used in this project (Section 3), a 6-team league has "
        "6!·5!·2^{15} ≈ 2.8 × 10^{9} chromosomes and an 18-team league has about 2.6 × 10^{76}. "
        "Second, the Travelling Tournament Problem is NP-hard [3], [13], so no known algorithm "
        "solves every instance exactly in polynomial time. Phase 2 therefore uses evolutionary search "
        "(a Genetic Algorithm) and evolutionary search plus local improvement (a Memetic Algorithm), "
        "as planned in Phase 1."))

    x.append(h2("2.2 Project Idea and Main Functionalities"))
    x.append(para(
        "The application is one Python file, `sports_tournament_algorithms_Code.py`, which holds the "
        "schedule model, the fitness function, the GA, the MA, an independent schedule checker and a "
        "command-line interface. The tests (`tests/test_main_code.py`) and the experiment scripts "
        "(`experiments/run_experiments.py`, `experiments/plot_results.py`) and the GUI (`gui/app.py`, "
        "built with Streamlit [23]) only import it, so the GUI holds no algorithm code. Every "
        "functionality is available both in the GUI, which has five tabs (Section 5.5), and on the "
        "command line."))
    x.append(table(
        ["#", "Functionality", "Where it is in the GUI", "Working fully?"],
        [["1", "Choose an instance: a number of teams with constant or circular distances, or a JSON file with team names, a distance matrix, a streak limit, a penalty weight and the rounds in which a venue is unavailable",
          "Tab 1 League: generate, pick a file from `data/` or upload one; shows the distance matrix and the unavailable venues. Command line: `--teams`, `--dataset`", "Yes"],
         ["2", "Choose the algorithm: GA, or the MA with one of five local searches (SA, tabu, hill climbing, great deluge, VNS)",
          "Tab 2 Algorithm. Command line: `--algorithm ga|sa|tabu|hill|great_deluge|vns|all`", "Yes"],
         ["3", "Set the run parameters: population, generations, elites, crossover and mutation rates, local-search steps, stall limit, evaluation budget, seed and the hill-climbing options",
          "Tab 2 Algorithm (checked before a run). Command line: `--population`, `--max-evals`, `--seed` and the other options", "Yes"],
         ["4", "See the result of a run: fitness, travel, streak violations, venue conflicts, evaluations and time against the circle-method baseline; the schedule as a coloured team-by-round chart; the convergence plot",
          "Tab 3 Run and results. Command line: printed after each run; `--show-schedule`, `--chart-dir`", "Yes"],
         ["5", "Compare several algorithms side by side on the same league, seed and budget",
          "Tab 4 Compare (table, convergence overlay, one chart per algorithm). Command line: `--algorithm all`", "Yes"],
         ["6", "Export the schedule, the results and the chart",
          "Tab 5 Export (CSV and PNG downloads). Command line: `--output file.json`", "Yes"],
         ["7", "Check that a schedule is a valid mirrored double round-robin, independently of the decoder",
          "Tab 3 shows the checker's verdict after every run (`schedule_errors`, `is_valid`)", "Yes"],
         ["8", "Repeat runs over several seeds and instances, save every run to CSV and draw the comparison charts",
          "Scripts only: `experiments/run_experiments.py`, then `experiments/plot_results.py`", "Yes (scripts)"]],
        [450, 3500, 3376, 1700]))

    x.append(h2("2.3 Similar Applications in the Market"))
    x.append(para(
        "Real league organisers use scheduling tools today, which shows the practical value of the "
        "problem: a fixture list decides how far teams travel, how often they play away in a row and "
        "how fair the season is. The applications below are real and can be checked at the links "
        "given. [TO DO: each team member tries at least one tool and confirms or corrects its row.]"))
    x.append(table(
        ["Application", "Maker and link", "What it does well", "What your project adds"],
        [["LeagueLobster", "LeagueLobster, leaguelobster.com",
          "Generates league schedules automatically for many teams and venues, with time-slot and venue settings",
          "Explicit travel-distance objective and streak limit, two search algorithms compared under the same budget, open code"],
         ["TeamSnap", "TeamSnap, teamsnap.com",
          "Team management: schedules, availability, messaging and payments for clubs",
          "Optimises the fixture itself rather than only storing and sharing it"],
         ["Challonge", "Challonge, challonge.com",
          "Creates brackets and round-robin tournaments quickly and shows live standings",
          "Home/away venue planning and travel minimisation for a full double round-robin season"],
         ["LeagueApps", "LeagueApps, leagueapps.com",
          "Registration, payments and scheduling for youth and adult leagues",
          "A measurable quality score (travel + penalty) and a validity check of every schedule"]],
        [1700, 2200, 2563, 2563]))

    x.append(h2("2.4 Summary of Phase 1 Findings"))
    x.append(para(
        "Phase 1 reviewed ten studies in two families (Figure 2.1). Genetic Algorithms [1]–[5] evolve a "
        "population of schedules with selection, crossover and mutation only. The swapping-based GA "
        "of [1] matched the lower bound on 6 of 9 constant-distance sizes but finished 6 trips above it "
        "at n = 16 (348 against 342), and [3] reported slower convergence for n ≥ 12, which it linked to "
        "the absence of local search. Memetic Algorithms [6]–[10] add a local search to each child: "
        "constraint-propagation repair [6], simulated annealing with home/away and team-swap moves [7], "
        "tabu search [8], [10] and home-game rescheduling [9]. They gave better feasibility and lower "
        "penalties on constrained leagues [6], [8] and a 1.58% gap on a real 24-team league [7], at a "
        "much higher cost per child (up to 938 s in [7])."))
    x.append(img.add(FIG + "diagrams/fig_classification_tree.png", 14.0,
                     "Figure 2.1: Classification of the approaches reviewed in Phase 1, drawn as a tree."))
    x.append(para(
        "Three newer studies were added after the Phase 1 feedback. Khelifa et al. [11] hybridise "
        "biogeography-based optimisation with integer programming and report results that outperform "
        "earlier methods on the NL16 instance of the unconstrained TTP. Verduin et al. [12] show how "
        "hard it is to generate valid TTP schedules at random for a GA's first population, which "
        "supports the valid-by-construction encoding used here. Van Bulck et al. [13] survey TTP "
        "variants, benchmarks and bounds. Together with [5], where a randomised local search beat "
        "NSGA-II on 72 of 118 instances, they suggest that well-designed local moves matter as much as "
        "the population."))
    x.append(para("From this review the team expected three things, which are tested in Section 6.3:"))
    x.append(bullets([
        "**E1.** With the same evaluation budget, the MA reaches better schedules than the GA on "
        "larger leagues (n ≥ 12), because local search speeds up convergence [3], [7].",
        "**E2.** On small leagues the GA is already close to the best value, so the MA gives little "
        "extra quality for its extra cost [1].",
        "**E3.** The MA costs more time per generation, roughly (1 + L) times the GA, where L is the "
        "number of local-search evaluations per child (Phase 1, Section 7.2)."]))

    x.append(h2("2.5 Phase 2 Objectives"))
    x.append(para("Phase 2 had five objectives:"))
    x.append(bullets([
        "Build and test a schedule model in which every chromosome decodes to a valid mirrored double "
        "round-robin, and check every schedule with an independent validator (the TA's first priority).",
        "Implement a fitness function, travel distance plus a penalty for streak violations, and test it "
        "on schedules checked by hand: the Phase 1 example gives f = 53 before and f = 50 after one "
        "mutation, as in Phase 1 Figure 4.2.",
        "Implement the two required algorithms: the GA (Section 3.1) and the MA with simulated annealing "
        "(Section 3.2), as designed in Phase 1.",
        "Add four more local searches to the same MA (tabu search, hill climbing, great deluge and "
        "variable neighbourhood search) to see whether the choice of local search matters more than "
        "adding one.",
        "Compare all of them on the same instances, with the same evaluation budget and several seeds, "
        "reporting mean, best, standard deviation, time and memory (the TA's third priority)."]))
    x.append(para(
        "The team has five members, so no extra component is required. The GUI is built with Streamlit "
        "(Section 5.5) [TO DO: GUI owner]. As a stretch goal from Phase 1, the fitness also supports "
        "venue availability: a team cannot play at home in a round in which its venue is unavailable."))
    return "".join(x)


def section3(img):
    x = [h1("3. Methodology")]
    x.append(para(
        "All six algorithms share one schedule model, one fitness function and one set of moves, so any "
        "difference between their results comes from the search itself. The shared model is described "
        "first, then the GA (3.1), the MA with simulated annealing (3.2) and the four other "
        "local-search variants of the MA (3.3)."))
    x.append(h2("3.0 Shared Schedule Model and Fitness"))
    x.append(para(
        "**Representation.** A chromosome is a triple (π, ρ, H) (class `Chromosome`). The circle method "
        "builds n − 1 base rounds B[0..n−2]; each base round pairs up the positions 0..n−1, and every "
        "pair of positions meets in exactly one base round. In the code, `pi[p]` is the team placed at "
        "position p. (Phase 1 defined π the other way round, as the position of each team, and decoded "
        "with its inverse; both describe the same set of schedules, and the search is unaffected.) "
        "`rho[r]` is the base round played in round r, and `home_bits[k][m] = 1` means the team at the "
        "lower position of pair m of base round k plays at home. The second half mirrors the first, so "
        "every decoded schedule satisfies both hard rules and no repair step is needed."))
    x.append(para(
        "**Fitness.** f = Dist + λ·V, where Dist is the total travel distance and V counts the rounds in "
        "which a team's home or away streak is longer than U = 3. By default λ = n(2n − 1)·max D + 1, "
        "which is larger than any possible total distance, so removing one violation is always worth "
        "more than any saving in distance. When a league lists rounds in which a venue is unavailable, "
        "the fitness becomes f = Dist + λ·(V + C), where C counts the home games played at an "
        "unavailable venue (venue conflicts); an away game in such a round is allowed. With no "
        "unavailable venues C = 0, so the results on the other instances are unchanged."))
    x.append(para(
        "**Moves.** An H/A flip inverts one bit of H, which reverses one game and its mirror. A team swap "
        "exchanges two entries of π. A round swap exchanges two entries of ρ. With constant distances a "
        "team swap only renames two teams and cannot change f."))
    x.append(code_block([
        "Input: n (even); distance matrix D; streak limit U; penalty λ; chromosome (π, ρ, H)",
        "Output: base rounds B; schedule (list of rounds of (home, away) pairs); fitness f",
        "",
        "Procedure BASEROUNDS(n)",
        " 1  for k ← 0 to n − 2 do",
        " 2      B[k] ← {(k, n − 1)}",
        " 3      for a ← 1 to n/2 − 1 do",
        " 4          x ← (k + a) mod (n − 1);  y ← (k − a) mod (n − 1)",
        " 5          add (min(x, y), max(x, y)) to B[k]",
        " 6      sort B[k]",
        " 7  return B",
        "",
        "Procedure DECODE(π, ρ, H)",
        " 8  check that π and ρ are permutations and H has the right shape",
        " 9  for r ← 0 to n − 2 do                     ▷ first half",
        "10      k ← ρ[r]",
        "11      for each pair m = (p, q) of B[k] do",
        "12          a ← π[p];  b ← π[q]                  ▷ π[p] is the team at position p",
        "13          if H[k][m] = 1 then add (a, b) to round r else add (b, a) to round r",
        "14  second half ← every round of the first half with home and away swapped",
        "15  return first half + second half",
        "",
        "Procedure FITNESS(schedule)",
        "16  dist ← 0;  viol ← 0;  conf ← 0",
        "17  for each team t do",
        "18      loc ← t;  prev ← none;  run ← 0",
        "19      for each round of the schedule do",
        "20          find the pair (home, away) that contains t   ▷ linear scan of n/2 pairs",
        "21          if t = home then kind ← H; venue ← t  else kind ← A; venue ← home",
        "22          dist ← dist + D[loc][venue];  loc ← venue",
        "23          if kind = prev then run ← run + 1 else run ← 1",
        "24          prev ← kind;  if run > U then viol ← viol + 1;  if kind = H and t's venue is unavailable then conf ← conf + 1",
        "25      dist ← dist + D[loc][t]                ▷ return home after the last round",
        "26  return dist + λ·(viol + conf)"],
        caption="Algorithm 3.1: Base rounds, decoding and fitness (matches `TournamentProblem`)."))
    x.append(para(
        "Line 20 scans the n/2 pairs of a round to find the team, so one fitness evaluation costs "
        "O(n · 2(n − 1) · n/2) = O(n³) in this implementation, rather than the O(n²) estimated in Phase 1. "
        "Section 5.3 compares this with the measured growth."))

    # ---------------- GA
    x.append(h2("3.1 Algorithm 1: Genetic Algorithm (GA)"))
    x.append(h3("3.1.1 Description and design choices"))
    x.append(para(
        "The GA (class `GeneticAlgorithm`) keeps a population of P chromosomes. Each generation, the E "
        "best chromosomes are copied unchanged (elitism, as in [1], [3]); the rest of the next "
        "population is filled with children. Each child has two parents chosen by tournaments of size 2 "
        "(the smaller f wins). With probability pc the child is made by crossover: order crossover (OX) "
        "on π and on ρ [20], so both stay permutations, and each row of H taken whole from one parent or "
        "the other with probability ½. Otherwise the child is a copy of the first parent. With "
        "probability pm one random move (H/A flip, team swap or round swap) is applied to the child."))
    x.append(para(
        "These choices follow the Phase 1 design. Because every chromosome is valid, the operators "
        "never have to repair anything; this is the main design decision of the project, and [12] "
        "shows why it matters (random TTP schedules are almost never valid). Tournament selection was "
        "kept because it only compares two fitness values and does not depend on the scale of f, "
        "which matters here because λ makes violated schedules thousands of times worse than valid ones."))
    x.append(para(
        "**Stopping rule.** The run stops when the generation limit G_{max} is reached, when the best "
        "fitness has not improved for G_{stall} generations, or (added in Phase 2) when the number of "
        "fitness evaluations reaches the budget E_{max}. The budget is checked after each generation, "
        "as planned in Phase 1. In the experiments G_{max} and G_{stall} are set very high, so every "
        "algorithm stops on the same rule: E_{max} = 50,000 evaluations."))
    x.append(h3("3.1.2 Pseudocode"))
    x.append(code_block([
        "Input: problem (n, D, U, λ); P; E; pc; pm; G_max; G_stall; E_max (optional); seed",
        "Output: best chromosome, its fitness, evaluations used, history",
        "",
        " 1  rng ← Random(seed);  evals ← 0",
        " 2  Pop ← P random chromosomes (random π, random ρ, random H)",
        " 3  score every chromosome of Pop (evals ← evals + P)",
        " 4  best ← fittest chromosome of Pop;  stall ← 0",
        " 5  for g ← 1 to G_max do",
        " 6      Next ← copies of the E fittest chromosomes of Pop",
        " 7      while |Next| < P do",
        " 8          X ← TOURNAMENT(Pop);  Y ← TOURNAMENT(Pop)",
        " 9          if rng < pc then child ← CROSSOVER(X, Y) else child ← copy of X",
        "10          if rng < pm then MUTATE(child)",
        "11          add child to Next",
        "12      Pop ← Next;  score every chromosome of Pop (evals ← evals + P)",
        "13      if the best of Pop is better than best then best ← it;  stall ← 0",
        "14      else stall ← stall + 1",
        "15      record (g, f(best)) in history",
        "16      if stall ≥ G_stall or (E_max given and evals ≥ E_max) then stop",
        "17  return best",
        "",
        "TOURNAMENT(Pop): draw two different chromosomes; return the one with the smaller f",
        "CROSSOVER(X, Y): π′ ← OX(πX, πY);  ρ′ ← OX(ρX, ρY);  H′[k] ← HX[k] or HY[k] (prob. ½ each)",
        "OX(u, v): cut points a ≤ b;  w[a..b] ← u[a..b];  fill the other places, starting after b",
        "          and wrapping round, with the genes of v not yet in w, in the order they appear in v",
        "MUTATE(C): one of H/A flip, team swap, round swap, chosen with probability 1/3 each"],
        caption="Algorithm 3.2: Genetic algorithm (matches `GeneticAlgorithm.run`)."))
    x.append(para(
        "Line 12 re-scores the whole population, including the E elites, whose fitness is already "
        "known. These E extra evaluations per generation are counted in the budget, so the GA spends "
        "about E/P = 15% of its budget re-scoring elites. This is a small inefficiency of the code, "
        "noted in Section 6.5."))
    x.append(h3("3.1.3 Flowchart"))
    x.append(img.add(FIG + "phase1/p1_page16_0.png", 8.0,
                     "Figure 3.1: Flowchart of the GA (Phase 1 Figure 4.1, drawn by the team). In Phase 2 the "
                     "stop test also includes the evaluation budget E_max, and no known bound is used."))
    x.append(h3("3.1.4 Implementation details"))
    x.append(bullets([
        "**Data structures.** A chromosome is a dataclass of three Python lists; `clone()` copies them. "
        "A schedule is a list of 2(n − 1) rounds, each a list of n/2 (home, away) tuples. Fitness "
        "results are stored in an `Evaluation` dataclass (fitness, travel, violations).",
        "**Randomness.** Every random choice goes through one `random.Random(seed)` object, so a run "
        "can be repeated exactly.",
        "**Counting.** `GeneticAlgorithm.evaluate` adds one to `self.evaluations` before calling the "
        "problem's fitness, so every evaluation, including those inside local search, is counted.",
        "**Output.** `run()` returns the best chromosome, its evaluation, the number of generations and "
        "evaluations, the run time from `time.perf_counter()` and the history of the best fitness."]))
    x.append(h3("3.1.5 Code extracts"))
    x.append(code_block([
        "def order_crossover(self, first, second):",
        "    left, right = sorted(self.rng.sample(range(len(first)), 2))",
        "    child = [None] * len(first)",
        "    child[left:right + 1] = first[left:right + 1]          # keep a slice of parent 1",
        "    used = set(first[left:right + 1])",
        "    remaining = [gene for gene in second if gene not in used]   # parent 2 order",
        "    positions = list(range(right + 1, len(first))) + list(range(left))",
        "    for position, gene in zip(positions, remaining):",
        "        child[position] = gene",
        "    return [int(gene) for gene in child]"],
        caption="Code extract 3.1: order crossover. The slice of the first parent is kept; the other "
                "places are filled in the order of the second parent, so the child is a permutation."))
    x.append(code_block([
        "for generation in range(1, self.generations + 1):",
        "    ranked = sorted(range(len(scores)), key=lambda i: scores[i].fitness)",
        "    next_pop = [population[i].clone() for i in ranked[:self.elite_count]]   # elitism",
        "    while len(next_pop) < self.population_size:",
        "        p1 = self.tournament_selection(population, scores)",
        "        p2 = self.tournament_selection(population, scores)",
        "        child = self.crossover(p1, p2) if self.rng.random() < self.crossover_rate else p1.clone()",
        "        if self.rng.random() < self.mutation_rate:",
        "            self.mutate(child)",
        "        next_pop.append(child)",
        "    population = next_pop",
        "    scores = [self.evaluate(ind) for ind in population]",
        "    ...",
        "    if stall >= self.stall_limit or self._budget_spent():",
        "        break"],
        caption="Code extract 3.2: one GA generation and the stopping test."))

    # ---------------- MA + SA
    x.append(h2("3.2 Algorithm 2: Memetic Algorithm with Simulated Annealing (MA+SA)"))
    x.append(h3("3.2.1 Description and design choices"))
    x.append(para(
        "The MA (class `MemeticAlgorithm`) is the GA of Section 3.1 with one extra step: each child is "
        "scored and then improved by a short local search before it joins the next population. The "
        "improved chromosome replaces the child, so improvements are inherited. As planned in Phase 1, "
        "the main local search is the simulated annealing of [7], [15]: from the child, it tries a "
        "random H/A flip or team swap (probability ½ each). A move that does not make f worse is "
        "always accepted; a move that makes f worse by Δ > 0 is accepted with probability e^{−Δ/T}. "
        "The temperature T starts at T_{0} = 2.0 and is multiplied by α = 0.8 after every M = 5 moves, "
        "until it falls below T_{min} = 0.3. The best chromosome seen is returned."))
    x.append(para(
        "**Cost.** These settings give 9 temperature levels of 5 moves, so every child costs exactly "
        "45 extra evaluations. Unlike the other local searches, the SA does not use the `local_search_steps` "
        "setting. The MA also keeps the scores of its elites instead of re-scoring them. Under the same "
        "budget the MA therefore completes far fewer generations than the GA (Section 5.2), which is "
        "exactly the trade-off Phase 1 asked to measure."))
    x.append(para(
        "**Why these values.** The temperature range was chosen in Phase 1 for constant-distance "
        "instances, where one move changes the distance by about 1 to 3. With CIRC distances a move can "
        "change Dist by more, so the SA accepts fewer uphill moves there and behaves more like a "
        "greedy search; with λ in the thousands it never accepts a move that adds a violation."))
    x.append(h3("3.2.2 Pseudocode"))
    x.append(code_block([
        "Input: as Algorithm 3.2, plus a local search LS (here SA: T0 = 2.0, α = 0.8, M = 5, Tmin = 0.3)",
        "Output: best chromosome, its fitness, evaluations used, history",
        "",
        " 1  Pop ← P random chromosomes;  score them (evals ← P);  best ← fittest;  stall ← 0",
        " 2  for g ← 1 to G_max do",
        " 3      Next ← copies of the E fittest of Pop, with their known scores",
        " 4      while |Next| < P do",
        " 5          X ← TOURNAMENT(Pop);  Y ← TOURNAMENT(Pop)",
        " 6          if rng < pc then child ← CROSSOVER(X, Y) else child ← copy of X",
        " 7          if rng < pm then MUTATE(child)",
        " 8          f(child) ← FITNESS(child)                    ▷ evals ← evals + 1",
        " 9          (child, f(child)) ← LS(child, f(child))      ▷ extra evaluations",
        "10          add child and f(child) to Next",
        "11      Pop ← Next;  update best and stall;  record history",
        "12      if stall ≥ G_stall or (E_max given and evals ≥ E_max) then stop",
        "13  return best",
        "",
        "Procedure SA(C, f(C))",
        "14  cur ← C;  best ← C;  T ← T0",
        "15  while T > Tmin do",
        "16      repeat M times",
        "17          move ← H/A flip with probability ½, otherwise team swap",
        "18          cand ← move applied to a copy of cur;  Δ ← f(cand) − f(cur)",
        "19          if Δ ≤ 0 or rng < exp(−Δ / T) then cur ← cand",
        "20          if f(cur) < f(best) then best ← copy of cur",
        "21      T ← α · T",
        "22  return best, f(best)"],
        caption="Algorithm 3.3: Memetic algorithm with simulated-annealing local search "
                "(matches `MemeticAlgorithm.run` and `_simulated_annealing`)."))
    x.append(h3("3.2.3 Flowcharts"))
    x.append(img.add(FIG + "phase1/p1_page20_0.png", 8.5,
                     "Figure 3.2: Flowchart of the MA (Phase 1 Figure 4.3, drawn by the team). The shaded "
                     "step is the local search; Section 3.3 replaces it with other local searches."))
    x.append(img.add(FIG + "phase1/p1_page21_0.png", 7.5,
                     "Figure 3.3: Flowchart of the simulated-annealing local search (Phase 1 Figure 4.4, "
                     "drawn by the team)."))
    x.append(h3("3.2.4 Implementation details"))
    x.append(bullets([
        "`MemeticAlgorithm` inherits from `GeneticAlgorithm`, so selection, crossover, mutation and "
        "counting are exactly the same code; only `run()` and the local searches are new.",
        "`neighbour(chromosome, move)` returns a modified copy and never changes its input, so a "
        "rejected move needs no undo.",
        "`local_improve` picks the local search from a dictionary of methods, so all five variants "
        "share the same MA loop.",
        "Unlike the GA, the MA keeps a list of scores next to the population, so elites are not "
        "re-scored."]))
    x.append(h3("3.2.5 Code extract"))
    x.append(code_block([
        "temperature, alpha, moves_per_temperature, minimum_temperature = 2.0, 0.8, 5, 0.3",
        "while temperature > minimum_temperature:",
        "    for _ in range(moves_per_temperature):",
        "        move = \"ha_flip\" if self.rng.random() < 0.5 else \"team_swap\"",
        "        candidate = self.neighbour(current, move)",
        "        candidate_score = self.evaluate(candidate)",
        "        delta = candidate_score.fitness - current_score.fitness",
        "        if delta <= 0 or self.rng.random() < math.exp(-delta / temperature):",
        "            current, current_score = candidate, candidate_score   # accept",
        "        if current_score.fitness < best_score.fitness:",
        "            best, best_score = current.clone(), current_score",
        "    temperature *= alpha                                          # cool down",
        "return best, best_score"],
        caption="Code extract 3.3: the simulated-annealing local search. A worse move is accepted with "
                "probability e^(−Δ/T), which falls as T cools."))

    # ---------------- other local searches
    x.append(h2("3.3 MA Variants with Other Local Searches"))
    x.append(para(
        "The MA loop of Algorithm 3.3 stays the same; only line 9 changes. Each variant below receives "
        "the child and its fitness and returns a chromosome that is never worse. L = `local_search_steps` "
        "(8 in the experiments) bounds the work of each search."))
    x.append(h3("3.3.1 Hill climbing (improved in Phase 2)"))
    x.append(para(
        "Hill climbing [19] moves to a better neighbour while one exists. Testing every neighbour is too "
        "expensive (there are 442 moves for n = 18), so each step samples K = 5 random neighbours. The "
        "first version always tried all 5, stopped at the first tie and also tried team swaps on "
        "constant-distance instances, where they cannot help. The Phase 2 version adds three changes: "
        "**first improvement** (a step ends as soon as a better neighbour is found), **sideways moves** "
        "(up to S = 2 moves to an equal neighbour are allowed, to cross flat areas [19]) and **useful "
        "moves only** (team swaps are left out when all distances are equal)."))
    x.append(code_block([
        "Input: child C, f(C); steps L; samples K; sideways limit S; first-improvement flag",
        "Output: a chromosome at least as good as C, and its fitness",
        "",
        " 1  current ← copy of C;  sideways_left ← S",
        " 2  moves ← {H/A flip, round swap}, plus team swap if the distances are not all equal",
        " 3  repeat L times",
        " 4      best_cand ← none",
        " 5      repeat K times",
        " 6          cand ← a random move from moves applied to a copy of current",
        " 7          if best_cand is none or f(cand) < f(best_cand) then best_cand ← cand",
        " 8          if first-improvement and f(best_cand) < f(current) then leave this loop",
        " 9      if f(best_cand) < f(current) then current ← best_cand             ▷ uphill",
        "10      else if f(best_cand) = f(current) and sideways_left > 0 then",
        "11          current ← best_cand;  sideways_left ← sideways_left − 1       ▷ sideways",
        "12      else stop                                                       ▷ stuck",
        "13  return current, f(current)"],
        caption="Algorithm 3.4: Sampled hill climbing with first improvement and sideways moves "
                "(matches `_hill_climbing`)."))
    x.append(img.add(FIG + "diagrams/fig_hill_flowchart.png", 9.0,
                     "Figure 3.4: Flowchart of the hill-climbing local search (Algorithm 3.4). "
                     "[TO DO: redraw by the team]"))
    x.append(para(
        "A worked example on the 6-team constant-distance league (λ = 10) shows how it behaves. The child "
        "starts at f = 90 (50 trips, 4 violations). Step 1 tries two round swaps (f = 106) and then an "
        "H/A flip that gives f = 52, so it moves at once; step 2 improves to 51 with one try; step 3 "
        "reaches 49 after four tries; step 4 finds only equal neighbours and makes one sideways move; "
        "step 5 finds nothing better or equal and stops. The child improved from 90 to 49 for 18 "
        "evaluations."))
    x.append(h3("3.3.2 Tabu search"))
    x.append(para(
        "Tabu search [16] moves to the best of 5 random neighbours at every step, even if it is worse, "
        "and keeps a short memory (tenure max(3, ⌊L/3⌋) = 3) of recently visited chromosomes so that it "
        "does not go straight back. A tabu chromosome is still allowed if it beats the best found so far "
        "(aspiration). It runs for L steps and returns the best chromosome seen, so it costs exactly "
        "5L = 40 evaluations per child."))
    x.append(code_block([
        " 1  current ← C;  best ← C;  tabu ← empty queue",
        " 2  repeat L times",
        " 3      sample 5 random neighbours of current and score them",
        " 4      keep those not in tabu, or better than best (aspiration)",
        " 5      if none is kept then continue",
        " 6      current ← the best kept neighbour;  push it on tabu (drop the oldest beyond the tenure)",
        " 7      if f(current) < f(best) then best ← copy of current",
        " 8  return best"],
        caption="Algorithm 3.5: Tabu-search local search (matches `_tabu_search`)."))
    x.append(h3("3.3.3 Great deluge"))
    x.append(para(
        "The great deluge [17] accepts any neighbour whose fitness is below a 'water level'. The level "
        "starts at 1.10·f(C) + 1 and falls in equal steps over the L moves towards 0.90·f(C), so the "
        "search starts permissive and becomes strict. It costs L = 8 evaluations per child."))
    x.append(code_block([
        " 1  current ← C;  best ← C;  level ← 1.10·f(C) + 1",
        " 2  decrement ← max(0.01, (level − max(0, 0.90·f(C))) / L)",
        " 3  repeat L times",
        " 4      cand ← random neighbour of current",
        " 5      if f(cand) ≤ level then current ← cand",
        " 6      if f(current) < f(best) then best ← copy of current",
        " 7      level ← level − decrement",
        " 8  return best"],
        caption="Algorithm 3.6: Great-deluge local search (matches `_great_deluge`)."))
    x.append(h3("3.3.4 Variable neighbourhood search (VNS)"))
    x.append(para(
        "VNS [18] uses the three moves as three neighbourhoods, in the order H/A flip, team swap, round "
        "swap. It tries one random move from the current neighbourhood; if it improves, it is accepted "
        "and the search returns to the first neighbourhood, otherwise it moves on to the next. It also "
        "costs L = 8 evaluations per child."))
    x.append(code_block([
        " 1  current ← C;  best ← C;  k ← 0;  N ← (H/A flip, team swap, round swap)",
        " 2  repeat L times",
        " 3      cand ← random move of type N[k] applied to current",
        " 4      if f(cand) < f(current) then current ← cand;  k ← 0;  update best",
        " 5      else k ← (k + 1) mod 3",
        " 6  return best"],
        caption="Algorithm 3.7: Variable neighbourhood search (matches `_variable_neighbourhood_search`)."))

    x.append(para("Key modules and functions (one row per important function).", keep_next=True, before=200))
    rows = [
        ["sports_tournament_algorithms_Code.py", "Chromosome", "Holds (π, ρ, H); clone() copies it"],
        ["", "TournamentProblem.__init__", "Checks the teams and distance matrix, sets λ, builds the base rounds"],
        ["", "TournamentProblem._build_base_rounds", "Circle method (Algorithm 3.1, lines 1–7)"],
        ["", "TournamentProblem.decode", "Chromosome to mirrored schedule (lines 8–15)"],
        ["", "TournamentProblem.evaluate", "Travel distance, streak violations, venue conflicts and fitness (lines 16–26)"],
        ["", "TournamentProblem.baseline", "Fixed circle-method schedule used as a reference"],
        ["", "GeneticAlgorithm.random_chromosome", "Random π, ρ and H (initial population)"],
        ["", "GeneticAlgorithm.tournament_selection", "Tournament of size 2"],
        ["", "GeneticAlgorithm.order_crossover / crossover", "OX on π and ρ; row-wise exchange of H"],
        ["", "GeneticAlgorithm.mutate / neighbour", "H/A flip, team swap, round swap"],
        ["", "GeneticAlgorithm.run", "GA main loop with elitism and the three stopping rules"],
        ["", "MemeticAlgorithm.run", "MA main loop: GA plus local search on every child"],
        ["", "MemeticAlgorithm._simulated_annealing", "SA local search (Algorithm 3.3)"],
        ["", "MemeticAlgorithm._hill_climbing", "Sampled hill climbing (Algorithm 3.4)"],
        ["", "MemeticAlgorithm._tabu_search / _great_deluge / _variable_neighbourhood_search", "Algorithms 3.5–3.7"],
        ["", "TournamentProblem.schedule_table / rounds_to_table", "Schedule as a team-by-round table (+j home, −j away)"],
        ["", "schedule_errors / is_valid", "Independent check of a schedule's hard rules (does not use decode)"],
        ["", "format_schedule", "Prints a schedule table (v Tj = home, @ Tj = away)"],
        ["", "schedule_chart", "Coloured team-by-round chart of a schedule (matplotlib)"],
        ["", "main / load_problem / problem_from_dict / save_json", "Command line, instance loading (with the unavailable venues) and JSON export"],
        ["gui/app.py", "run_algorithm, schedule_csv and the five tabs", "Streamlit GUI; calls only the main file"],
        ["tests/test_gui.py", "main", "Drives the GUI with Streamlit's AppTest: run, compare, example file, export"],
        ["tests/test_main_code.py", "test functions and fuzz", "Hand-checked decoding and fitness, 11 broken schedules, GA and MA checks, 10,000 random schedules per n"],
        ["experiments/run_experiments.py", "calibrate / main_runs / memory_runs / benchmark_runs", "Calibration, main comparison, memory, NL benchmark and availability runs; writes CSV files"],
        ["experiments/plot_results.py", "(script)", "Summary statistics and the charts of Section 5"],
    ]
    x.append(table(["Module or file", "Function or class", "Purpose", "Written by"],
                   [r + [""] for r in rows], [2300, 2900, 2826, 1000], size=18))
    return "".join(x)


def section4(calib_rows, env):
    x = [h1("4. Experimental Setup"), h2("4.1 Test Cases and Problem Instances")]
    x.append(para(
        "Two generated instance families were used at four sizes each, n = 6, 10, 14 and 18, so the "
        "problem grows from 30 to 306 fixtures. One extra size, CON16, was added only to compare with "
        "the published result of [1] at n = 16. The NL benchmark leagues were added to compare with "
        "published best-known values, and one league with unavailable venues (AV10) tests the "
        "availability constraint."))
    x.append(table(
        ["Instance or size", "Description", "Source (generated, benchmark, dataset)", "Why you chose it"],
        [["CON6, CON10, CON14, CON18", "Constant distance: D[i][j] = 1 for i ≠ j, so Dist counts trips; U = 3",
          "Generated, following the constant-distance mTTP of [1]", "Same objective as [1]; trips are easy to check by hand"],
         ["CON16", "As above, n = 16", "Generated as above", "[1] reports 348 trips against a bound of 342 at n = 16"],
         ["CIRC6, CIRC10, CIRC14, CIRC18", "Circular distance: D[i][j] = min(|i − j|, n − |i − j|); teams sit on a circle",
          "Generated from the standard CIRC definition of the TTP benchmark set [13], [14]", "Distances differ, so team swaps matter; used by [3], [7]"],
         ["NL4, NL6, …, NL16", "Air distances between National League baseball cities (the first n of 16 teams); U = 3",
          "Benchmark [14], files `NLn_Mirrored.xml` of the RobinX repository [24]", "Real distances with published best-known mirrored values; used by [7]"],
         ["AV10", "CIRC10 plus 20 unavailable (team, round) pairs: each venue cannot host in 2 of the 18 rounds",
          "Generated (seed 2026), never a round and its mirror for the same team", "Tests venue availability, the Phase 1 stretch goal"]],
        [2000, 2700, 2326, 2000]))
    x.append(h2("4.2 Dataset"))
    x.append(para(
        "The CON and CIRC instances are generated by `distances()` in `experiments/run_experiments.py` "
        "from the two formulas in Table 4.1, so they can be rebuilt exactly. The NL distance matrix was "
        "read from the RobinX instance files [24]; NL4 to NL16 use the first n rows and columns of the "
        "same 16 × 16 matrix. It was saved in our JSON league format as `data/nl/NL4.json` … "
        "`NL16.json`, together with the best known mirrored travel and lower bound listed in the "
        "repository. Two checks confirm the copy: the matrix is symmetric and its row sums match the "
        "source, and searching all 9,216 chromosomes of NL4 gives 8,276, the proven optimum. AV10 is "
        "`data/avail10.json`."))
    x.append(h2("4.3 Parameter Configuration"))
    best = calib_rows
    x.append(para(
        "The population size P and mutation rate pm were tuned on CIRC10 with a 20,000-evaluation "
        "budget, 3 seeds and both the GA and MA+SA, over P ∈ {20, 30, 40} and pm ∈ {0.25, 0.5, 0.8}. "
        "The setting with the lowest mean fitness over both algorithms was kept for every algorithm and "
        "instance, as Phase 1 planned. The best three settings were:"))
    x.append(table(["Rank", "P", "pm", "Mean fitness (GA and MA+SA, CIRC10)"],
                   [[str(i + 1), str(p), f"{m:.2f}", f"{v:.1f}"] for i, (p, m, v) in enumerate(best[:3])]
                   + [["…", "…", "…", "…"], [str(len(best)), str(best[-1][0]), f"{best[-1][1]:.2f}", f"{best[-1][2]:.1f}"]],
                   [1200, 1200, 1200, 5426], caption="Table 4.2: Calibration of P and pm (results/calibration.csv)."))
    x.append(table(
        ["Algorithm", "Parameter", "Value(s) used", "How you chose it (tuning)"],
        [["All", "Population P; elites E", "20; 3", "P calibrated (Table 4.2); E = 15% of P"],
         ["All", "Crossover pc; mutation pm", "0.9; 0.5", "pc from the code's default (Phase 1 suggested 0.9–1.0 [1], [7]); pm calibrated"],
         ["All", "Evaluation budget E_max", "50,000 per run", "Same for every algorithm (TA requirement); large enough for n = 18 to settle"],
         ["All", "G_max; G_stall", "10^9; 10^9 (disabled)", "So that the budget is the only stopping rule"],
         ["All", "Streak limit U; penalty λ", "3; n(2n − 1)·max D + 1", "U from [3]; λ larger than any total distance"],
         ["MA (all)", "Local-search steps L", "8", "Default of the command line"],
         ["MA+SA", "T0, α, M, Tmin", "2.0, 0.8, 5, 0.3 (45 evaluations per child)", "Phase 1 values (fixed in the code)"],
         ["MA+Hill", "Samples K; sideways S; first improvement", "5; 2; on", "Phase 2 improvement; compared with the first version"],
         ["MA+Tabu", "Candidates per step; tenure", "5; 3", "Code defaults (tenure = max(3, ⌊L/3⌋))"],
         ["MA+Great deluge", "Start level; end level", "1.10·f + 1; 0.90·f", "Code defaults"],
         ["MA+VNS", "Neighbourhood order", "H/A flip, team swap, round swap", "Code default"]],
        [1700, 2300, 2400, 2626], caption="Table 4.3: Parameters used in every experiment."))
    x.append(h2("4.4 Experimental Environment"))
    x.append(table(
        ["Item", "Details"],
        [["Hardware (CPU, RAM)", env["cpu"]],
         ["Operating system", env["os"]],
         ["Python version", env["python"]],
         ["Libraries and versions", env["libs"]],
         ["Development platform and IDE", "[TO DO: confirm the IDE each member used, e.g. VS Code]; Git and GitHub (OTG2005/AI-Project)"],
         ["Runs per experiment", "10 seeds (0–9) for each of the 6 algorithms: 540 runs on the 9 generated instances, 420 on NL4–NL16 "
                                 "and 60 on AV10; 4 runs in parallel (one per process); memory measured separately, one run at a time"]],
        [2600, 6426]))
    return "".join(x)


REFERENCES = [
    "T. Rutjanisarakul and T. Jiarasuksakun, \"A sport tournament scheduling by genetic algorithm with swapping method,\" ARPN Journal of Engineering and Applied Sciences, vol. 13, no. 14, pp. 5796–5800, Jul. 2018 (preprint: arXiv:1704.04879, doi: 10.48550/arXiv.1704.04879).",
    "L. Barone, L. While, P. Hughes, and P. Hingston, \"Fixture-scheduling for the Australian Football League using a multi-objective evolutionary algorithm,\" in Proc. 2006 IEEE Congress on Evolutionary Computation (CEC), Vancouver, BC, Canada, Jul. 2006, pp. 954–961, doi: 10.1109/CEC.2006.1688413.",
    "M. Khelifa, D. Boughaci, and E. Aïmeur, \"An enhanced genetic algorithm with a new crossover operator for the traveling tournament problem,\" in Proc. 2017 4th Int. Conf. on Control, Decision and Information Technologies (CoDIT), Barcelona, Spain: IEEE, Apr. 2017, pp. 1072–1077.",
    "A. Haldar, S. Mondal, A. Mukherjee, and K. Chatterjee, \"A comparative analysis of application of genetic algorithm and particle swarm optimization in solving traveling tournament problem (TTP),\" International Journal of Bioinformatics and Intelligent Computing (IJBIC), vol. 1, no. 2, pp. 142–150, Aug. 2022, doi: 10.61797/ijbic.v1i2.168.",
    "C. Xiang, Z. Wu, D. van den Berg, and T. Weise, \"Randomized local search vs. NSGA-II vs. frequency fitness assignment on the traveling tournament problem,\" in Proc. 16th Int. Joint Conf. on Computational Intelligence (IJCCI 2024) – ECTA, SCITEPRESS, 2024, pp. 38–49, doi: 10.5220/0012891500003837.",
    "J. Schönberger, D. C. Mattfeld, and H. Kopfer, \"Memetic algorithm timetabling for non-commercial sport leagues,\" European Journal of Operational Research, vol. 153, no. 1, pp. 102–116, Feb. 2004, doi: 10.1016/S0377-2217(03)00102-4.",
    "F. L. Biajoli and L. A. N. Lorena, \"Mirrored traveling tournament problem: An evolutionary approach,\" in Advances in Artificial Intelligence – IBERAMIA-SBIA 2006, Lecture Notes in Computer Science, vol. 4140, Berlin, Germany: Springer, 2006, pp. 208–217, doi: 10.1007/11874850_25.",
    "C. Cotta, I. Dotú, A. J. Fernández, and P. Van Hentenryck, \"Scheduling social golfers with memetic evolutionary programming,\" in Hybrid Metaheuristics (HM 2006), Lecture Notes in Computer Science, vol. 4030, Berlin, Germany: Springer, 2006, pp. 150–161, doi: 10.1007/11890584_12.",
    "D. Van Bulck and D. R. Goossens, \"Handling fairness issues in time-relaxed tournaments with availability constraints,\" Computers & Operations Research, vol. 115, p. 104856, Mar. 2020, doi: 10.1016/j.cor.2019.104856.",
    "B. Javadi, H. H. Ledari, N. M. Amiri, and M. Abdali, \"A memetic algorithm designed for solving graph coloring problems: A round-robin sports scheduling case study,\" Journal of Mathematical Techniques and Computational Mathematics, vol. 3, no. 3, pp. 1–13, Mar. 2024, doi: 10.33140/JMTCM.03.03.06.",
    "M. Khelifa, S. Harous, S. Mezzoudj, and M. A. Hacini, \"Hybridizing biogeography-based optimization and integer programming for solving the travelling tournament problem in sport scheduling,\" An International Journal of Optimization and Control: Theories & Applications (IJOCTA), vol. 15, no. 2, pp. 264–280, 2025, doi: 10.36922/ijocta.1726.",
    "K. Verduin, R. Horn, O. van Eck, R. Jansen, T. Weise, and D. van den Berg, \"The traveling tournament problem: Rows-first versus columns-first,\" in Proc. 26th Int. Conf. on Enterprise Information Systems (ICEIS 2024), vol. 1, SCITEPRESS, 2024, pp. 447–455, doi: 10.5220/0012557700003690.",
    "D. Van Bulck, F. Yang, D. Goossens, and M. Trick, \"The traveling tournament problem: An overview,\" arXiv preprint arXiv:2609.03612, Sep. 2026, doi: 10.48550/arXiv.2609.03612.",
    "K. Easton, G. Nemhauser, and M. Trick, \"The traveling tournament problem description and benchmarks,\" in Principles and Practice of Constraint Programming – CP 2001, Lecture Notes in Computer Science, vol. 2239, Berlin, Germany: Springer, 2001, pp. 580–584.",
    "S. Kirkpatrick, C. D. Gelatt, and M. P. Vecchi, \"Optimization by simulated annealing,\" Science, vol. 220, no. 4598, pp. 671–680, 1983.",
    "F. Glover, \"Tabu search – Part I,\" ORSA Journal on Computing, vol. 1, no. 3, pp. 190–206, 1989.",
    "G. Dueck, \"New optimization heuristics: The great deluge algorithm and the record-to-record travel,\" Journal of Computational Physics, vol. 104, no. 1, pp. 86–92, 1993.",
    "N. Mladenović and P. Hansen, \"Variable neighborhood search,\" Computers & Operations Research, vol. 24, no. 11, pp. 1097–1100, 1997.",
    "S. Russell and P. Norvig, Artificial Intelligence: A Modern Approach, 4th ed. Hoboken, NJ, USA: Pearson, 2020, ch. 4 (local search, hill climbing and sideways moves).",
    "L. Davis, \"Applying adaptive algorithms to epistatic domains,\" in Proc. 9th Int. Joint Conf. on Artificial Intelligence (IJCAI), 1985, pp. 162–164.",
    "Python Software Foundation, \"tracemalloc — Trace memory allocations,\" Python 3.13 documentation. [Online]. Available: https://docs.python.org/3.13/library/tracemalloc.html",
    "J. D. Hunter, \"Matplotlib: A 2D graphics environment,\" Computing in Science & Engineering, vol. 9, no. 3, pp. 90–95, 2007.",
    "Snowflake Inc., \"Streamlit documentation,\" version 1.68. [Online]. Available: https://docs.streamlit.io",
    "D. Van Bulck, D. Goossens, J. Schönberger, and M. Guajardo, \"RobinX: A three-field classification and unified data format for round-robin sports timetabling,\" European Journal of Operational Research, vol. 280, no. 2, pp. 568–580, 2020, doi: 10.1016/j.ejor.2019.07.023. Instances: https://robinxval.ugent.be/RobinX/travelRepo.php (accessed Dec. 2026).",
]


def section8():
    x = [h1("8. References")]
    for i, ref in enumerate(REFERENCES, 1):
        x.append(para(f"[{i}] {ref}", after=100, line=276, size=21))
    return "".join(x)
