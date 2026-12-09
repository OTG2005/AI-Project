"""Streamlit GUI for the Sports Scheduler (template sections 2.2 and 5.5).

Run from the repository root:
    streamlit run gui/app.py

The GUI holds no algorithm code: it only calls sports_tournament_algorithms_Code.py.
Tabs: 1 League, 2 Algorithm, 3 Run and results, 4 Compare, 5 Export.
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import streamlit as st  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import sports_tournament_algorithms_Code as F  # noqa: E402

LABELS = F.ALGORITHM_LABELS
COLOURS = {"ga": "#1f4e79", "sa": "#c55a11", "tabu": "#548235", "hill": "#7030a0",
           "great_deluge": "#bf9000", "vns": "#2e9fb5"}


# ---------------------------------------------------------------------------------------
# Helpers (no algorithm logic: everything below calls the main file)
# ---------------------------------------------------------------------------------------
def generated_league(n: int, kind: str) -> dict:
    if kind == "Constant (every pair 1 apart)":
        matrix = [[0 if i == j else 1 for j in range(n)] for i in range(n)]
    else:
        matrix = [[min(abs(i - j), n - abs(i - j)) for j in range(n)] for i in range(n)]
    return {"name": f"generated, {kind.split()[0].lower()} distances",
            "teams": [f"T{i + 1}" for i in range(n)], "distance_matrix": matrix, "max_streak": 3}


class EvaluationLog(list):
    """History list that also records how many evaluations had been used (for fair plots)."""

    def __init__(self, algorithm):
        super().__init__()
        self.algorithm = algorithm

    def append(self, item):
        super().append(dict(item, evaluations=self.algorithm.evaluations))


def build_algorithm(problem, name: str, settings: dict):
    common = dict(problem=problem, population_size=settings["population"],
                  generations=settings["generations"], elite_count=settings["elites"],
                  crossover_rate=settings["crossover"], mutation_rate=settings["mutation"],
                  stall_limit=settings["stall"], seed=settings["seed"],
                  max_evaluations=settings["budget"])
    if name == "ga":
        return F.GeneticAlgorithm(**common)
    return F.MemeticAlgorithm(**common, local_search=name, local_search_steps=settings["local_steps"],
                              hill_samples=settings["hill_samples"], hill_sideways=settings["hill_sideways"])


def run_algorithm(problem, name: str, settings: dict) -> dict:
    algorithm = build_algorithm(problem, name, settings)
    algorithm.history = EvaluationLog(algorithm)
    result = algorithm.run()
    table = problem.schedule_table(result["best_chromosome"])
    result["valid"] = F.is_valid(table)
    result["errors"] = F.schedule_errors(table)
    result["name"] = name
    return result


def score_row(label: str, score, result: dict | None = None) -> dict:
    row = {"algorithm": label, "fitness": score.fitness, "travel": score.travel_distance,
           "streak violations": score.streak_violations, "venue conflicts": score.venue_conflicts}
    if result is not None:
        row.update({"evaluations": result["fitness_evaluations"],
                    "generations": result["generations_completed"],
                    "time (s)": round(result["execution_seconds"], 3),
                    "valid schedule": "yes" if result["valid"] else "NO"})
    return row


def baseline_text(problem) -> str:
    score = problem.evaluate(problem.baseline())
    text = (f"Baseline (fixed circle-method schedule): f = {score.fitness:g}, travel {score.travel_distance:g}, "
            f"{score.streak_violations} streak violations")
    if problem.unavailable:
        text += f", {score.venue_conflicts} venue conflicts"
    return text + "."


def convergence_figure(results: list[dict]):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for result in results:
        xs = [h["evaluations"] for h in result["history"]]
        ys = [h["best_fitness"] for h in result["history"]]
        ax.plot(xs, ys, color=COLOURS[result["name"]], label=LABELS[result["name"]], lw=1.6)
    ax.set_yscale("log")
    ax.set_xlabel("fitness evaluations used")
    ax.set_ylabel("best fitness so far (log)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def schedule_csv(problem, chromosome) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["round", "home", "away", "home venue unavailable"])
    for r, matches in enumerate(problem.decode(chromosome)):
        for home, away in matches:
            writer.writerow([r + 1, problem.teams[home], problem.teams[away],
                             "yes" if (home, r) in problem.unavailable else ""])
    return out.getvalue()


def results_csv(rows: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


# ---------------------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------------------
st.set_page_config(page_title="Sports Scheduler", layout="wide")
st.title("Sports Scheduler")
st.caption("Mirrored double round-robin leagues scheduled by a Genetic Algorithm and a Memetic "
           "Algorithm. Group 36, 26CSCI05I Logic and Artificial Intelligence.")
state = st.session_state

tab_league, tab_algorithm, tab_run, tab_compare, tab_export = st.tabs(
    ["1 · League", "2 · Algorithm", "3 · Run and results", "4 · Compare", "5 · Export"])

# 1. League ------------------------------------------------------------------------------
with tab_league:
    st.subheader("Choose the league")
    source = st.radio("League source", ["Generate", "Example file", "Upload a JSON file"], horizontal=True)
    data, error = None, None
    if source == "Generate":
        c1, c2, c3 = st.columns(3)
        n = c1.number_input("Number of teams (even, at least 4)", 4, 30, 10, step=2)
        kind = c2.selectbox("Distances", ["Circular (teams on a circle)", "Constant (every pair 1 apart)"])
        streak = c3.number_input("Longest allowed home or away run", 1, 10, 3)
        data = generated_league(int(n), kind)
        data["max_streak"] = int(streak)
    elif source == "Example file":
        files = sorted((ROOT / "data").glob("*.json"))
        chosen = st.selectbox("File in data/", files, format_func=lambda p: p.name)
        data = json.loads(chosen.read_text(encoding="utf-8"))
    else:
        upload = st.file_uploader("League JSON file (format in README, section 3)", type="json")
        if upload is not None:
            try:
                data = json.loads(upload.getvalue().decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as exc:
                error = f"Could not read the file: {exc}"
    if data is not None:
        try:
            problem = F.problem_from_dict(data)
            state.problem, state.league_name = problem, data.get("name", f"{problem.n}-team league")
        except (ValueError, KeyError, TypeError) as exc:
            error = f"This league is not valid: {exc}"
    if error:
        st.error(error)
    if "problem" in state:
        problem = state.problem
        st.success(f"League ready: {state.league_name}: {problem.n} teams, {2 * (problem.n - 1)} rounds, "
                   f"{problem.n * (problem.n - 1)} games, at most {problem.max_streak} home or away games "
                   f"in a row, penalty λ = {problem.penalty_weight:g}.")
        st.write("Distance matrix")
        st.dataframe([{"team": name, **{other: problem.distances[i][j] for j, other in enumerate(problem.teams)}}
                      for i, name in enumerate(problem.teams)], hide_index=True)
        if problem.unavailable:
            st.write("Venues unavailable (a home game here is a venue conflict)")
            st.dataframe([{"team": problem.teams[t], "round": r + 1} for t, r in sorted(problem.unavailable)])

# 2. Algorithm ---------------------------------------------------------------------------
with tab_algorithm:
    st.subheader("Choose the algorithm and its parameters")
    algorithm = st.selectbox("Algorithm", list(LABELS), format_func=LABELS.get, index=1)
    c1, c2, c3, c4 = st.columns(4)
    settings = {
        "population": c1.number_input("Population size P", 4, 200, 20),
        "elites": c2.number_input("Elites E", 1, 20, 3),
        "crossover": c3.slider("Crossover rate pc", 0.0, 1.0, 0.9, 0.05),
        "mutation": c4.slider("Mutation rate pm", 0.0, 1.0, 0.5, 0.05),
        "budget": c1.number_input("Evaluation budget (stops the run)", 100, 500_000, 20_000, step=1000),
        "generations": c2.number_input("Maximum generations", 1, 1_000_000, 100_000),
        "stall": c3.number_input("Stop after this many generations without improvement", 1, 1_000_000, 100_000),
        "seed": c4.number_input("Random seed", 0, 10**6, 0),
        "local_steps": c1.number_input("Local-search steps L (MA)", 1, 100, 8),
        "hill_samples": c2.number_input("Hill climbing: neighbours sampled per step", 1, 50, 5),
        "hill_sideways": c3.number_input("Hill climbing: sideways moves allowed", 0, 20, 2),
    }
    settings = {k: (float(v) if k in ("crossover", "mutation") else int(v)) for k, v in settings.items()}
    if settings["elites"] >= settings["population"]:
        st.error("Elites E must be smaller than the population size P.")
    if settings["budget"] < settings["population"]:
        st.error("The evaluation budget must be at least the population size P.")
    state.algorithm, state.settings = algorithm, settings
    st.info(f"Selected: **{LABELS[algorithm]}** with P = {settings['population']}, E = {settings['elites']}, "
            f"pc = {settings['crossover']}, pm = {settings['mutation']}, budget = {settings['budget']:,} "
            "evaluations. The budget is checked after each generation, so a run can go slightly over it.")
    if algorithm in ("tabu", "great_deluge", "vns"):
        st.warning("This local search is not covered in the course labs; it is included as an extra.")

# 3. Run and results ---------------------------------------------------------------------
with tab_run:
    st.subheader("Run and results")
    ready = "problem" in state and state.settings["elites"] < state.settings["population"] \
        and state.settings["budget"] >= state.settings["population"]
    if not ready:
        st.info("Choose a valid league (tab 1) and parameters (tab 2) first.")
    elif st.button(f"Run {LABELS[state.algorithm]}", type="primary"):
        with st.spinner("Running..."):
            state.run_result = run_algorithm(state.problem, state.algorithm, state.settings)
            state.run_problem = state.problem
    if "run_result" in state:
        result, problem = state.run_result, state.run_problem
        score = result["evaluation"]
        baseline = problem.evaluate(problem.baseline())
        cols = st.columns(6)
        cols[0].metric("Fitness f", f"{score.fitness:g}", f"{score.fitness - baseline.fitness:g} vs baseline",
                       delta_color="inverse")
        cols[1].metric("Travel", f"{score.travel_distance:g}")
        cols[2].metric("Streak violations", score.streak_violations)
        cols[3].metric("Venue conflicts", score.venue_conflicts)
        cols[4].metric("Evaluations", f"{result['fitness_evaluations']:,}")
        cols[5].metric("Time", f"{result['execution_seconds']:.2f} s")
        if result["valid"]:
            st.success("Checked: every team plays once per round, every fixture is played once at each venue, "
                       "and the second half mirrors the first.")
        else:
            st.error("The schedule checker found problems: " + "; ".join(result["errors"]))
        st.write("**Schedule** (blue = home, orange = away; each cell names the opponent)")
        st.pyplot(F.schedule_chart(problem, result["best_chromosome"],
                                   f"{LABELS[result['name']]}: travel {score.travel_distance:g}"))
        with st.expander("Schedule as text"):
            st.code(F.format_schedule(problem.schedule_table(result["best_chromosome"]), problem.teams))
        st.write("**Convergence**")
        st.pyplot(convergence_figure([result]))
        st.dataframe([score_row(LABELS[result["name"]], score, result)], hide_index=True)
        st.caption(baseline_text(problem))

# 4. Compare -----------------------------------------------------------------------------
with tab_compare:
    st.subheader("GA and MA side by side")
    st.write("Every algorithm gets the same league, parameters, seed and evaluation budget (tab 2).")
    chosen = st.multiselect("Algorithms to compare", list(LABELS), default=["ga", "sa", "hill"],
                            format_func=LABELS.get)
    if not ready:
        st.info("Choose a valid league (tab 1) and parameters (tab 2) first.")
    elif chosen and st.button("Run the comparison", type="primary"):
        progress = st.progress(0.0)
        results = []
        for i, name in enumerate(chosen):
            results.append(run_algorithm(state.problem, name, state.settings))
            progress.progress((i + 1) / len(chosen), text=f"Finished {LABELS[name]}")
        state.compare_results, state.compare_problem = results, state.problem
    if "compare_results" in state:
        results, problem = state.compare_results, state.compare_problem
        rows = [score_row(LABELS[r["name"]], r["evaluation"], r) for r in results]
        st.dataframe(rows, hide_index=True)
        st.caption(baseline_text(problem))
        best = min(results, key=lambda r: r["evaluation"].fitness)
        st.write(f"Lowest fitness: **{LABELS[best['name']]}** (f = {best['evaluation'].fitness:g}).")
        st.pyplot(convergence_figure(results))
        columns = st.columns(2)
        for i, result in enumerate(results):
            with columns[i % 2]:
                st.pyplot(F.schedule_chart(problem, result["best_chromosome"],
                                           f"{LABELS[result['name']]}: travel "
                                           f"{result['evaluation'].travel_distance:g}"))

# 5. Export ------------------------------------------------------------------------------
with tab_export:
    st.subheader("Export")
    exported = False
    if "run_result" in state:
        result, problem = state.run_result, state.run_problem
        exported = True
        st.write(f"Last single run: {LABELS[result['name']]}")
        c1, c2, c3 = st.columns(3)
        c1.download_button("Schedule (CSV)", schedule_csv(problem, result["best_chromosome"]),
                           f"schedule_{result['name']}.csv", "text/csv")
        c2.download_button("Results (CSV)", results_csv([score_row(LABELS[result["name"]], result["evaluation"], result)]),
                           f"results_{result['name']}.csv", "text/csv")
        figure = F.schedule_chart(problem, result["best_chromosome"], LABELS[result["name"]])
        image = io.BytesIO()
        figure.savefig(image, format="png", dpi=150)
        c3.download_button("Schedule chart (PNG)", image.getvalue(), f"schedule_{result['name']}.png", "image/png")
    if "compare_results" in state:
        results, problem = state.compare_results, state.compare_problem
        exported = True
        st.write("Last comparison")
        rows = [score_row(LABELS[r["name"]], r["evaluation"], r) for r in results]
        st.download_button("Comparison results (CSV)", results_csv(rows), "comparison.csv", "text/csv")
        all_schedules = "".join(f"# {LABELS[r['name']]}\n" + schedule_csv(problem, r["best_chromosome"])
                                for r in results)
        st.download_button("All compared schedules (CSV)", all_schedules, "comparison_schedules.csv", "text/csv")
    if not exported:
        st.info("Run an algorithm (tab 3) or a comparison (tab 4) first.")
