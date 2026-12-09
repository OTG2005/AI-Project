"""Phase 2 experiments: calibration, main comparison and memory runs.

Everything is imported from sports_tournament_algorithms_Code.py, the main code.

Usage (from the repository root):
    python experiments/run_experiments.py calib             grid over population P and mutation pm
    python experiments/run_experiments.py main [P pm]       all algorithms x instances x seeds
    python experiments/run_experiments.py memory [P pm]     peak memory with tracemalloc
    python experiments/run_experiments.py nl [P pm]         NL4-NL16 benchmark leagues (data/benchmarks/nl)
    python experiments/run_experiments.py avail [P pm]      AV10 league with unavailable venues
P and pm default to 20 and 0.5, the best calibration setting, used in the report.
Results are written to results/csv/*.csv and results/logs/histories.json;
python experiments/plot_results.py then draws the figures.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
import time
import tracemalloc
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import sports_tournament_algorithms_Code as F  # noqa: E402

RESULTS = ROOT / "results" / "csv"
LOGS = ROOT / "results" / "logs"
ALGORITHMS = ["ga", "sa", "tabu", "hill", "great_deluge", "vns"]
SIZES = [6, 10, 14, 18]
SEEDS = list(range(10))
BUDGET = 50_000
LOCAL_STEPS = 8
ELITES = 3
CROSSOVER = 0.9
STALL = 10**9
GENERATIONS = 10**9


def distances(family: str, n: int) -> list[list[int]]:
    if family == "CON":
        return [[0 if i == j else 1 for j in range(n)] for i in range(n)]
    if family == "CIRC":
        return [[min(abs(i - j), n - abs(i - j)) for j in range(n)] for i in range(n)]
    raise ValueError(family)


def make_problem(family: str, n: int) -> F.TournamentProblem:
    if family == "NL":
        return F.load_problem(str(ROOT / "data" / "benchmarks" / "nl" / f"NL{n}.json"), n)
    if family == "AV":
        return F.load_problem(str(ROOT / "data" / "examples" / f"avail{n}.json"), n)
    return F.TournamentProblem([f"T{i + 1}" for i in range(n)], distances(family, n), max_streak=3)


def make_algorithm(problem, name, seed, budget, population, mutation):
    common = dict(problem=problem, population_size=population, generations=GENERATIONS,
                  elite_count=ELITES, crossover_rate=CROSSOVER, mutation_rate=mutation,
                  stall_limit=STALL, seed=seed, max_evaluations=budget)
    if name == "ga":
        return F.GeneticAlgorithm(**common)
    return F.MemeticAlgorithm(**common, local_search=name, local_search_steps=LOCAL_STEPS)


class EvalHistory(list):
    def __init__(self, algorithm):
        super().__init__()
        self.algorithm = algorithm

    def append(self, item):
        super().append(dict(item, evaluations=self.algorithm.evaluations))


def run_one(task):
    family, n, name, seed, budget, population, mutation = task
    problem = make_problem(family, n)
    algorithm = make_algorithm(problem, name, seed, budget, population, mutation)
    algorithm.history = EvalHistory(algorithm)
    started = time.perf_counter()
    result = algorithm.run()
    elapsed_ms = (time.perf_counter() - started) * 1000
    best = result["best_chromosome"]
    score = result["evaluation"]
    check = problem.evaluate(best)
    return {
        "family": family, "n": n, "algorithm": name, "seed": seed,
        "budget": budget, "population": population, "mutation": mutation,
        "time_ms": round(elapsed_ms, 1),
        "evaluations": result["fitness_evaluations"],
        "generations": result["generations_completed"],
        "fitness": score.fitness, "travel": score.travel_distance,
        "violations": score.streak_violations,
        "venue_conflicts": score.venue_conflicts,
        "valid_schedule": F.is_valid(problem.schedule_table(best)),
        "rescored_equal": check.fitness == score.fitness,
        "history": [(h["evaluations"], h["best_fitness"]) for h in result["history"]],
    }


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = [k for k in rows[0] if k != "history"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in keys})


def calibrate():
    tasks = [("CIRC", 10, name, seed, 20_000, population, mutation)
             for name in ("ga", "sa")
             for population in (20, 30, 40)
             for mutation in (0.25, 0.5, 0.8)
             for seed in (0, 1, 2)]
    with Pool(4) as pool:
        rows = pool.map(run_one, tasks)
    write_csv(RESULTS / "calibration.csv", rows)
    summary = {}
    for row in rows:
        key = (row["population"], row["mutation"])
        summary.setdefault(key, []).append(row["fitness"])
    for key, values in sorted(summary.items(), key=lambda kv: statistics.mean(kv[1])):
        print(f"P={key[0]:2} pm={key[1]:.2f}: mean fitness over GA and MA+SA = {statistics.mean(values):.1f}")


def main_runs(population, mutation):
    tasks = [(family, n, name, seed, BUDGET, population, mutation)
             for family in ("CON", "CIRC") for n in SIZES
             for name in ALGORITHMS for seed in SEEDS]
    tasks += [("CON", 16, name, seed, BUDGET, population, mutation)
              for name in ALGORITHMS for seed in SEEDS]
    with Pool(4) as pool:
        rows = pool.map(run_one, tasks, chunksize=1)
    write_csv(RESULTS / "experiments.csv", rows)
    histories = {f"{r['family']}{r['n']}|{r['algorithm']}": r["history"]
                 for r in rows if r["seed"] == 0}
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "histories.json").write_text(json.dumps(histories), encoding="utf-8")
    print(f"{len(rows)} runs; all valid: {all(r['valid_schedule'] for r in rows)}; "
          f"all rescored equal: {all(r['rescored_equal'] for r in rows)}")


def memory_runs(population, mutation):
    rows = []
    for family in ("CON", "CIRC"):
        for n in SIZES:
            for name in ALGORITHMS:
                problem = make_problem(family, n)
                algorithm = make_algorithm(problem, name, 0, 5_000, population, mutation)
                tracemalloc.start()
                algorithm.run()
                _, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                rows.append({"family": family, "n": n, "algorithm": name,
                             "peak_mb": round(peak / 2**20, 3)})
                print(rows[-1])
    write_csv(RESULTS / "memory.csv", rows)


def benchmark_runs(population, mutation, family, sizes, name):
    tasks = [(family, n, algorithm, seed, BUDGET, population, mutation)
             for n in sizes for algorithm in ALGORITHMS for seed in SEEDS]
    with Pool(4) as pool:
        rows = pool.map(run_one, sorted(tasks, key=lambda t: -t[1]), chunksize=1)
    write_csv(RESULTS / f"{name}.csv", rows)
    print(f"{len(rows)} runs; all valid: {all(r['valid_schedule'] for r in rows)}; "
          f"all rescored equal: {all(r['rescored_equal'] for r in rows)}")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "main"
    pop = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    pm = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    if stage == "calib":
        calibrate()
    elif stage == "main":
        main_runs(pop, pm)
    elif stage == "memory":
        memory_runs(pop, pm)
    elif stage == "nl":
        benchmark_runs(pop, pm, "NL", [4, 6, 8, 10, 12, 14, 16], "nl_benchmarks")
    elif stage == "avail":
        benchmark_runs(pop, pm, "AV", [10], "availability")
    else:
        raise SystemExit("stage must be calib, main, memory, nl or avail")
