"""Tests for sports_tournament_algorithms_Code.py, the main code of the project.

Run from the repository root:   python tests/test_main_code.py          (full: 10,000 chromosomes per n)
                                python tests/test_main_code.py --quick  (500 per n)
No packages needed. Every line prints PASS or FAIL, in the check() style of Lab 7.

  M1  base rounds, decoding and the schedule checker
  M2  fitness, checked by hand on the Phase 1 example (Fig. 4.2: 53 trips, 50 after one H/A flip)
  M4  GA: valid best schedule, best fitness never gets worse, same seed gives the same run
  M5  MA: the local search never returns a worse child, evaluations are counted, budget respected
"""
import copy
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import sports_tournament_algorithms_Code as F  # noqa: E402

FAILURES = []
TEAM_COUNTS = range(4, 21, 2)          # n = 4 .. 20


def check(what, got, expected):
    """PASS if got == expected, otherwise FAIL with both values (as in Lab 7)."""
    if got == expected:
        print("PASS ", what)
    else:
        print("FAIL ", what, "-> got", got, "but expected", expected)
        FAILURES.append(what)


def constant(n):
    return [[0 if i == j else 1 for j in range(n)] for i in range(n)]


def circular(n):
    return [[min(abs(i - j), n - abs(i - j)) for j in range(n)] for i in range(n)]


def problem(n, distances=None, penalty=None):
    return F.TournamentProblem([f"T{i + 1}" for i in range(n)], distances or constant(n),
                               max_streak=3, penalty_weight=penalty)


def mirror(first_half):
    """Full table from its first half: each row followed by the same row with signs reversed."""
    return [row + [-e for e in row] for row in first_half]


# Phase 1, Fig. 4.2. Phase 1 wrote pi as team -> position: T1..T6 at positions 2, 5, 1, 3, 0, 4.
# The code stores the inverse (position -> team), so pi = [4, 2, 0, 3, 5, 1].
PHASE1_PI = [2, 5, 1, 3, 0, 4]
CODE_PI = [0] * 6
for team, position in enumerate(PHASE1_PI):
    CODE_PI[position] = team
FIG42 = F.Chromosome(CODE_PI, [0, 2, 4, 3, 1],
                     [[0, 0, 1], [1, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
FIG42_BEFORE = mirror([[4, 2, -3, 6, -5],              # T1: v T4, v T2, @ T3, v T6, @ T5
                       [5, -1, -6, -4, 3],             # T2
                       [-6, -4, 1, 5, -2],             # T3
                       [-1, 3, -5, 2, -6],             # T4
                       [-2, 6, 4, -3, 1],              # T5
                       [3, -5, 2, -1, 4]])             # T6
FIG42_AFTER = copy.deepcopy(FIG42_BEFORE)              # H/A flip of T4-T6: T4 now hosts T6 in R5
FIG42_AFTER[3][4], FIG42_AFTER[5][4] = 6, -4
FIG42_AFTER[3][9], FIG42_AFTER[5][9] = -6, 4


def flipped_fig42():
    c = FIG42.clone()
    c.home_bits[1][2] ^= 1                             # third bit of base round 2, as in the figure
    return c


# ---------------------------------------------------------------------------------------- M1
def test_base_rounds():
    check("n = 4: base rounds worked out on paper", problem(4).base_rounds,
          [[(0, 3), (1, 2)], [(0, 2), (1, 3)], [(0, 1), (2, 3)]])
    fig = [[(1, 6), (2, 5), (3, 4)], [(1, 3), (2, 6), (4, 5)], [(1, 5), (2, 4), (3, 6)],
           [(1, 2), (3, 5), (4, 6)], [(1, 4), (2, 3), (5, 6)]]
    check("n = 6: the base rounds of Fig. 4.2", problem(6).base_rounds,
          [[(p - 1, q - 1) for p, q in rnd] for rnd in fig])
    ok = True
    for n in range(4, 41, 2):
        B = problem(n).base_rounds
        pairs = [pair for rnd in B for pair in rnd]
        ok = ok and len(B) == n - 1
        ok = ok and all(sorted(x for pair in rnd for x in pair) == list(range(n)) for rnd in B)
        ok = ok and sorted(pairs) == [(p, q) for p in range(n) for q in range(p + 1, n)]
    check("n = 4..40: n-1 perfect matchings, each pair of positions exactly once", ok, True)


def test_bad_input_is_refused():
    def refused(make):
        try:
            make()
            return False
        except ValueError:
            return True
    check("3 teams are refused", refused(lambda: problem(3)), True)
    check("2 teams are refused (the code needs at least 4)", refused(lambda: problem(2)), True)
    check("a non-symmetric distance matrix is refused",
          refused(lambda: problem(4, [[0, 1, 1, 1], [2, 0, 1, 1], [1, 1, 0, 1], [1, 1, 1, 0]])), True)
    P = problem(6)
    check("pi with a repeated team is refused by decode",
          refused(lambda: P.decode(F.Chromosome([0, 0, 1, 3, 4, 5], FIG42.rho, FIG42.home_bits))), True)
    check("a home/away gene that is not 0 or 1 is refused by decode",
          refused(lambda: P.decode(F.Chromosome(FIG42.pi, FIG42.rho, [[0, 2, 1]] + FIG42.home_bits[1:]))), True)


def test_decode_by_hand():
    P = problem(4)
    S = P.schedule_table(F.Chromosome([0, 1, 2, 3], [0, 1, 2], [[1, 1], [1, 1], [1, 1]]))
    check("n = 4: decoded schedule worked out on paper", S,
          mirror([[4, 3, 2], [3, 4, -1], [-2, -1, 4], [-1, -2, -3]]))
    P = problem(6)
    check("Fig. 4.2: the chromosome decodes into the figure's schedule", P.schedule_table(FIG42), FIG42_BEFORE)
    check("Fig. 4.2: after the H/A flip, T4 hosts T6 in R5 (and travels in R10)",
          P.schedule_table(flipped_fig42()), FIG42_AFTER)
    check("the flip did not change the parent chromosome", FIG42.home_bits[1], [1, 0, 0])


def test_checker_rejects_broken_schedules():
    def broken(change, mirrored=True):
        S = copy.deepcopy(FIG42_BEFORE)
        change(S)
        return F.schedule_errors(S, mirrored=mirrored)

    def set_entries(*cells):
        def change(S):
            for t, r, e in cells:
                S[t - 1][r - 1] = e
        return change

    check("Fig. 4.2 schedule is valid (before and after the flip)",
          (F.is_valid(FIG42_BEFORE), F.is_valid(FIG42_AFTER)), (True, True))
    cases = {
        "a team plays twice in one round": set_entries((1, 1, 5)),
        "a team plays itself": set_entries((1, 1, 1)),
        "an opponent that does not exist (T7)": set_entries((1, 1, 7)),
        "an empty entry (0)": set_entries((1, 1, 0)),
        "an entry that is not a whole number": set_entries((1, 1, 4.0)),
        "both teams claim to be at home": set_entries((4, 1, 1)),
        "both teams claim to be away": set_entries((1, 1, -4)),
        "a round with a missing column": lambda S: S[2].pop(),
        "an extra team row": lambda S: S.append(list(S[0])),
        "second half not mirrored (R6 and R7 swapped)":
            lambda S: [row.__setitem__(slice(5, 7), row[6:4:-1]) for row in S],
    }
    for name, change in cases.items():
        check(f"rejected: {name}", broken(change) != [], True)
    errors = broken(set_entries((1, 1, -4), (4, 1, 1)), mirrored=False)
    check("rejected without the mirror rule: an ordered fixture played twice and one missing",
          sorted(errors), ["T1 hosts T4 0 times, expected exactly once",
                           "T4 hosts T1 2 times, expected exactly once"])
    check("max_errors limits the number of messages",
          len(F.schedule_errors([[0] * 10 for _ in range(6)], max_errors=3)), 3)


def test_format_schedule():
    text = F.format_schedule(FIG42_BEFORE).splitlines()
    check("printed table: header starts Team R1 R2", text[0].split()[:3], ["Team", "R1", "R2"])
    check("printed table: first five rounds of T4 match Fig. 4.2", text[4].split()[:11],
          ["T4", "@", "T1", "v", "T3", "@", "T5", "v", "T2", "@", "T6"])


def fuzz(per_n):
    """Decode per_n random chromosomes for every n; every schedule must pass the checker."""
    start = time.perf_counter()
    for n in TEAM_COUNTS:
        P = problem(n)
        ga = F.GeneticAlgorithm(P, seed=2026)
        bad = sum(not F.is_valid(P.schedule_table(ga.random_chromosome())) for _ in range(per_n))
        check(f"n = {n:2}: {per_n} random chromosomes all decode to valid schedules", bad, 0)
    print(f"      fuzzing took {time.perf_counter() - start:.1f} s")


# ---------------------------------------------------------------------------------------- M2
def test_fitness_by_hand():
    P = problem(6, penalty=10)
    before, after = P.evaluate(FIG42), P.evaluate(flipped_fig42())
    check("Fig. 4.2: 53 trips before the H/A flip", (before.travel_distance, before.streak_violations), (53, 0))
    check("Fig. 4.2: 50 trips after the H/A flip", (after.travel_distance, after.streak_violations), (50, 0))
    check("Fig. 4.2: f = 53 and then f = 50 (lambda = 10)", (before.fitness, after.fitness), (53, 50))

    # n = 4, identity chromosome, lower position always hosts (table in test_decode_by_hand).
    # T1 is at home in R1-R3 and away in R4-R6; T4 is away in R1-R3 and at home in R4-R6.
    S4 = F.Chromosome([0, 1, 2, 3], [0, 1, 2], [[1, 1], [1, 1], [1, 1]])
    e = problem(4, penalty=10).evaluate(S4)
    # Worked out on paper (constant distance, one trip per move between venues):
    #   T1  H H H A A A  -> to T4, T3, T2, home          = 4 trips
    #   T2  H H A A A H  -> to T1, T3, T4, home          = 4 trips
    #   T3  A A H H H A  -> to T2, T1, home, T4, home    = 5 trips
    #   T4  A A A H H H  -> to T1, T2, T3, home          = 4 trips
    # Total 17 trips; no team has more than 3 home or 3 away games in a row.
    check("n = 4 identity schedule: 17 trips, 0 violations", (e.travel_distance, e.streak_violations), (17, 0))

    # A streak longer than 3 is counted: in 'all lower position hosts', T1 (position 0) hosts
    # every first-half game: 5 home games in a row (R1-R5), then 5 away (R6-R10): 2 + 2 violations.
    all_home = F.Chromosome(list(range(6)), list(range(5)), [[1, 1, 1]] * 5)
    v = problem(6, penalty=10).evaluate(all_home)
    check("T1 with 5 home then 5 away games gives violations", v.streak_violations >= 4, True)
    check("fitness = travel + lambda * violations", v.fitness, v.travel_distance + 10 * v.streak_violations)
    big = problem(6)
    check("default lambda is larger than any possible travel (one violation always costs more)",
          big.penalty_weight > 6 * (2 * 6 - 1) * 1, True)


def test_venue_availability():
    # Fig. 4.2: T1 is at home in R1 (v T4) and away in R2's mirror R7 (@ T2).
    blocked_home = F.TournamentProblem([f"T{i + 1}" for i in range(6)], constant(6),
                                       penalty_weight=10, unavailable=[(0, 0)])
    e = blocked_home.evaluate(FIG42)
    check("a home game at an unavailable venue is one conflict: f = 53 + 10",
          (e.travel_distance, e.venue_conflicts, e.fitness, e.feasible), (53, 1, 63, False))
    blocked_away = F.TournamentProblem([f"T{i + 1}" for i in range(6)], constant(6),
                                       penalty_weight=10, unavailable=[(0, 6)])
    e = blocked_away.evaluate(FIG42)
    check("an away game in a blocked round costs nothing (T1 is away in R7)",
          (e.venue_conflicts, e.fitness, e.feasible), (0, 53, True))
    data = {"teams": ["A", "B", "C", "D"], "distance_matrix": constant(4),
            "unavailable": [{"team": "B", "round": 2}, {"team": 4, "round": 6}]}
    check("league file: teams by name or by number, rounds from 1",
          sorted(F.problem_from_dict(data).unavailable), [(1, 1), (3, 5)])
    for bad in ([{"team": "Z", "round": 1}], [{"team": 1, "round": 7}], [{"team": 5, "round": 1}]):
        try:
            F.problem_from_dict(dict(data, unavailable=bad))
            check(f"bad unavailable entry {bad} is refused", "accepted", "ValueError")
        except ValueError:
            check(f"bad unavailable entry {bad} is refused", "ValueError", "ValueError")
    P = F.load_problem(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "examples", "avail10.json"), 0)
    settings = dict(population_size=20, mutation_rate=0.5, generations=10**6, stall_limit=10**6,
                    seed=0, max_evaluations=20_000)
    sa = F.MemeticAlgorithm(P, **settings, local_search="sa").run()["evaluation"]
    check("AV10 league (seed 0): MA+SA finds a schedule with no venue conflict and no long streak",
          sa.feasible, True)
    ga = F.GeneticAlgorithm(P, **settings).run()["evaluation"]
    check("AV10 league (seed 0): the GA has far fewer conflicts than the baseline (12)",
          ga.venue_conflicts <= 2 and ga.streak_violations == 0, True)
    check("AV10 league: the baseline breaks the availability rules", P.evaluate(P.baseline()).venue_conflicts > 0, True)


def test_nl_benchmarks():
    import itertools
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "benchmarks", "nl")
    for n in range(4, 17, 2):
        P = F.load_problem(os.path.join(folder, f"NL{n}.json"), 0)
        check(f"NL{n}: {n} teams, symmetric distances, ATL-NYM = 745",
              (P.n, P.distances[0][1], P.distances[1][0]), (n, 745, 745))
    # Search every chromosome of NL4: the best schedule must be the proven mirrored optimum, 8276.
    P = F.load_problem(os.path.join(folder, "NL4.json"), 0)
    best = min(P.evaluate(F.Chromosome(list(pi), list(rho), [list(bits[0:2]), list(bits[2:4]), list(bits[4:6])])).fitness
               for pi in itertools.permutations(range(4)) for rho in itertools.permutations(range(3))
               for bits in itertools.product((0, 1), repeat=6))
    check("NL4: searching all 9,216 chromosomes gives the proven optimum 8276", best, 8276)


def test_circular_distance():
    P = problem(6, circular(6))
    check("circular distance: neighbours on the circle are 1 apart, opposite teams 3",
          (P.distances[0][1], P.distances[0][3], P.distances[0][5]), (1, 3, 1))


# ---------------------------------------------------------------------------------------- M4 / M5
def run(name, n=6, seed=1, budget=None, distances=None):
    P = problem(n, distances)
    generations = 40 if budget is None else 10**6         # with a budget, only the budget stops the run
    common = dict(problem=P, population_size=12, generations=generations, elite_count=2,
                  crossover_rate=0.9, mutation_rate=0.5, stall_limit=1000, seed=seed,
                  max_evaluations=budget)
    if name == "ga":
        algorithm = F.GeneticAlgorithm(**common)
    else:
        algorithm = F.MemeticAlgorithm(**common, local_search=name, local_search_steps=4)
    return P, algorithm, algorithm.run()


def test_algorithms():
    for name in ["ga"] + list(F.MemeticAlgorithm.METHODS):
        P, algorithm, result = run(name, n=8, distances=circular(8))
        best = result["best_chromosome"]
        fits = [h["best_fitness"] for h in result["history"]]
        check(f"{name}: best schedule is valid", F.is_valid(P.schedule_table(best)), True)
        check(f"{name}: reported fitness equals a fresh evaluation",
              P.evaluate(best).fitness, result["evaluation"].fitness)
        check(f"{name}: best fitness never gets worse", all(b <= a for a, b in zip(fits, fits[1:])), True)
        check(f"{name}: every evaluation is counted",
              result["fitness_evaluations"], algorithm.evaluations)
        again = run(name, n=8, distances=circular(8))[2]
        check(f"{name}: the same seed gives the same run",
              (again["evaluation"].fitness, again["fitness_evaluations"]),
              (result["evaluation"].fitness, result["fitness_evaluations"]))
        beaten = run(name, n=8, budget=2000, distances=circular(8))[2]
        check(f"{name}: stops once the 2,000-evaluation budget is spent (checked after each generation)",
              2000 <= beaten["fitness_evaluations"] < 2000 + 12 * 60, True)


def test_local_search_never_worse():
    P = problem(8, circular(8))
    worse = 0
    for name in F.MemeticAlgorithm.METHODS:
        ma = F.MemeticAlgorithm(P, population_size=12, seed=3, local_search=name, local_search_steps=4)
        for _ in range(30):
            child = ma.random_chromosome()
            score = ma.evaluate(child)
            improved, improved_score = ma.local_improve(child, score)
            worse += improved_score.fitness > score.fitness
            worse += not F.is_valid(P.schedule_table(improved))
    check("all five local searches: 150 children, none made worse or invalid", worse, 0)


def test_beats_baseline():
    P, _, result = run("hill", n=6)
    check("MA+Hill beats the circle-method baseline on 6 teams",
          result["evaluation"].fitness < P.evaluate(P.baseline()).fitness, True)


# ----------------------------------------------------------------------------------------
def main():
    quick = "--quick" in sys.argv
    tests = [test_base_rounds, test_bad_input_is_refused, test_decode_by_hand,
             test_checker_rejects_broken_schedules, test_format_schedule,
             test_fitness_by_hand, test_venue_availability, test_nl_benchmarks, test_circular_distance,
             test_algorithms, test_local_search_never_worse, test_beats_baseline]
    for test in tests:
        print(f"\n-- {test.__name__}")
        test()
    print("\n-- fuzz")
    fuzz(500 if quick else 10_000)
    print(f"\n{'ALL PASSED' if not FAILURES else f'{len(FAILURES)} FAILED'}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
