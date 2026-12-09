"""Streamlit GUI for the Memetic Algorithm with Great Deluge local search (MA + GD).

Run locally from the repository root:
    streamlit run streamlit_app.py

The GUI holds no algorithm code: it builds a TournamentProblem, runs the classes of
sports_tournament_algorithms_Code.py and shows what they return.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import sports_tournament_algorithms_Code as F  # noqa: E402
from experiments.run_experiments import distances  # noqa: E402  (CON and CIRC leagues)

st.set_page_config(page_title="MA + Great Deluge", page_icon="🏟️", layout="wide")

HOME_COLOUR = "rgba(46, 160, 67, 0.25)"
AWAY_COLOUR = "rgba(219, 109, 40, 0.25)"
VIOLATION_COLOUR = "rgba(218, 54, 51, 0.55)"


# ---------------------------------------------------------------------------------------
# League
# ---------------------------------------------------------------------------------------
def build_problem(source: str, family: str, n: int, max_streak: int, upload) -> F.TournamentProblem:
    if source == "Generated league":
        return F.TournamentProblem([f"T{i + 1}" for i in range(n)], distances(family, n),
                                   max_streak=max_streak)
    if source == "Example file (data/circ6.json)":
        data = json.loads((ROOT / "data" / "circ6.json").read_text(encoding="utf-8"))
    else:
        if upload is None:
            raise ValueError("Upload a league JSON file first.")
        data = json.loads(upload.getvalue().decode("utf-8"))
    return F.TournamentProblem(data["teams"], data["distance_matrix"],
                               data.get("max_streak", 3), data.get("penalty_weight"))


# ---------------------------------------------------------------------------------------
# Runs
# ---------------------------------------------------------------------------------------
def run_algorithm(problem: F.TournamentProblem, name: str, settings: dict) -> dict:
    common = dict(problem=problem, population_size=settings["population"],
                  generations=settings["generations"], elite_count=settings["elites"],
                  crossover_rate=settings["crossover"], mutation_rate=settings["mutation"],
                  stall_limit=settings["stall"], seed=settings["seed"],
                  max_evaluations=settings["budget"])
    if name == "ga":
        algorithm = F.GeneticAlgorithm(**common)
    else:
        algorithm = F.MemeticAlgorithm(**common, local_search="great_deluge",
                                       local_search_steps=settings["local_steps"])
    return algorithm.run()


def trace_great_deluge(problem: F.TournamentProblem, steps: int, seed: int) -> dict:
    """Run _great_deluge once on one random child and record every candidate it scores.

    The evaluate and neighbour methods are wrapped on this one object only, to watch the
    search from outside; the search itself is the unchanged code of the main file.
    """
    ma = F.MemeticAlgorithm(problem, population_size=4, elite_count=1, seed=seed,
                            local_search="great_deluge", local_search_steps=steps)
    start = ma.random_chromosome()
    start_score = problem.evaluate(start)

    candidates: list[F.Evaluation] = []
    currents_passed: list[F.Chromosome] = []
    made: list[F.Chromosome] = []
    original_evaluate, original_neighbour = ma.evaluate, ma.neighbour

    def watched_neighbour(chromosome, move_type=None):
        currents_passed.append(chromosome)
        candidate = original_neighbour(chromosome, move_type)
        made.append(candidate)
        return candidate

    def watched_evaluate(chromosome):
        score = original_evaluate(chromosome)
        candidates.append(score)
        return score

    ma.neighbour, ma.evaluate = watched_neighbour, watched_evaluate
    best, best_score = ma._great_deluge(start, start_score)

    # A candidate was accepted when the next step starts from it.
    accepted = [currents_passed[i + 1] is made[i] for i in range(len(made) - 1)]
    accepted.append(candidates[-1].fitness <= _levels(start_score.fitness, steps)[-1])
    return {"start": start_score, "best": best_score, "candidates": candidates,
            "accepted": accepted, "levels": _levels(start_score.fitness, steps)}


def _levels(start_fitness: float, steps: int) -> list[float]:
    """The water level used at each step, as set in _great_deluge (for display only)."""
    level = start_fitness * 1.10 + 1.0
    decrement = max(0.01, (level - max(0.0, start_fitness * 0.90)) / steps)
    return [level - i * decrement for i in range(steps)]


# ---------------------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------------------
def schedule_frame(problem: F.TournamentProblem, chromosome: F.Chromosome) -> tuple[pd.DataFrame, list[list[bool]]]:
    table = problem.schedule_table(chromosome)
    names = problem.teams
    cells, too_long = [], []
    for row in table:
        cells.append([f"v {names[e - 1]}" if e > 0 else f"@ {names[-e - 1]}" for e in row])
        streak, previous, flags = 0, None, []
        for e in row:
            kind = e > 0
            streak = streak + 1 if kind == previous else 1
            previous = kind
            flags.append(streak > problem.max_streak)
        too_long.append(flags)
    frame = pd.DataFrame(cells, index=names, columns=[f"R{r + 1}" for r in range(len(table[0]))])
    frame.index.name = "Team"
    return frame, too_long


def styled_schedule(frame: pd.DataFrame, too_long: list[list[bool]]):
    def colour(data: pd.DataFrame) -> pd.DataFrame:
        styles = pd.DataFrame("", index=data.index, columns=data.columns)
        for t in range(len(data.index)):
            for r in range(len(data.columns)):
                if too_long[t][r]:
                    styles.iat[t, r] = f"background-color: {VIOLATION_COLOUR}"
                elif data.iat[t, r].startswith("v"):
                    styles.iat[t, r] = f"background-color: {HOME_COLOUR}"
                else:
                    styles.iat[t, r] = f"background-color: {AWAY_COLOUR}"
        return styles
    return frame.style.apply(colour, axis=None)


def summary_row(label: str, score: F.Evaluation, result: dict | None, valid: bool) -> dict:
    return {
        "Method": label,
        "Fitness": round(score.fitness, 2),
        "Travel": round(score.travel_distance, 2),
        "Streak violations": score.streak_violations,
        "Evaluations": result["fitness_evaluations"] if result else 1,
        "Generations": result["generations_completed"] if result else 0,
        "Time (s)": round(result["execution_seconds"], 3) if result else 0.0,
        "Valid schedule": "yes" if valid else "NO",
    }


def history_frame(label: str, result: dict) -> pd.DataFrame:
    frame = pd.DataFrame(result["history"])
    frame["Method"] = label
    return frame


def export_json(problem, baseline_score, results) -> str:
    output = {
        "teams": problem.teams, "max_streak": problem.max_streak,
        "penalty_weight": problem.penalty_weight,
        "baseline": {"fitness": baseline_score.fitness, "travel": baseline_score.travel_distance,
                     "violations": baseline_score.streak_violations},
        "runs": {},
    }
    for label, result in results.items():
        score = result["evaluation"]
        output["runs"][label] = {
            "fitness": score.fitness, "travel": score.travel_distance,
            "violations": score.streak_violations,
            "evaluations": result["fitness_evaluations"],
            "generations": result["generations_completed"],
            "seconds": result["execution_seconds"],
            "schedule": problem.schedule_dict(result["best_chromosome"]),
            "history": result["history"],
        }
    return json.dumps(output, indent=2)


# ---------------------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------------------
with st.sidebar:
    st.header("1 · League")
    source = st.radio("Source", ["Generated league", "Example file (data/circ6.json)", "Upload JSON"])
    family, n, max_streak, upload = "CIRC", 6, 3, None
    if source == "Generated league":
        family_label = st.selectbox("Distances", ["CIRC: teams on a circle", "CON: all distances 1"])
        family = family_label[:4].strip(":").strip()
        n = st.select_slider("Teams (n)", options=list(range(4, 21, 2)), value=6)
        max_streak = st.number_input("Max home/away streak", 1, 10, 3)
    elif source == "Upload JSON":
        upload = st.file_uploader("League file", type="json",
                                  help='Same format as data/circ6.json: "teams", "distance_matrix", '
                                       'optional "max_streak" and "penalty_weight".')

    st.header("2 · Parameters")
    population = st.number_input("Population P", 4, 200, 20)
    elites = st.number_input("Elites E", 1, 50, 3)
    crossover = st.slider("Crossover rate pc", 0.0, 1.0, 0.90, 0.05)
    mutation = st.slider("Mutation rate pm", 0.0, 1.0, 0.50, 0.05)
    local_steps = st.number_input("Great Deluge steps L", 1, 100, 8)
    budget = st.number_input("Evaluation budget", 100, 200_000, 10_000, step=1_000)
    generations = st.number_input("Max generations", 1, 100_000, 10_000)
    stall = st.number_input("Stop after this many generations without improvement", 1, 100_000, 10_000)
    seed = st.number_input("Seed", 0, 1_000_000, 42)
    compare_ga = st.checkbox("Also run the plain GA (same seed and budget)", value=True)
    run_clicked = st.button("Run", type="primary", use_container_width=True)


# ---------------------------------------------------------------------------------------
# Main page
# ---------------------------------------------------------------------------------------
st.title("Sports scheduling with MA + Great Deluge")
st.caption("Mirrored double round-robin · minimise total travel · "
           "no more than the maximum number of home or away games in a row")

try:
    problem = build_problem(source, family, int(n), int(max_streak), upload)
except (ValueError, KeyError, json.JSONDecodeError) as error:
    st.error(f"Could not build the league: {error}")
    st.stop()

if elites >= population:
    st.sidebar.error("Elites E must be smaller than the population P.")
    st.stop()
if budget < population:
    st.sidebar.error("The budget must be at least the population size.")
    st.stop()

settings = dict(population=int(population), elites=int(elites), crossover=float(crossover),
                mutation=float(mutation), local_steps=int(local_steps), budget=int(budget),
                generations=int(generations), stall=int(stall), seed=int(seed))

if run_clicked:
    with st.spinner("Running MA + Great Deluge…"):
        results = {"MA + Great Deluge": run_algorithm(problem, "great_deluge", settings)}
    if compare_ga:
        with st.spinner("Running the GA…"):
            results["GA"] = run_algorithm(problem, "ga", settings)
    st.session_state["run"] = {"problem": problem, "results": results, "settings": settings}

tab_results, tab_schedule, tab_deluge, tab_league = st.tabs(
    ["Results", "Schedule", "How Great Deluge works", "League"])

run = st.session_state.get("run")

with tab_results:
    if not run:
        st.info("Choose a league and parameters in the sidebar, then press **Run**.")
    else:
        problem_run = run["problem"]
        baseline = problem_run.baseline()
        baseline_score = problem_run.evaluate(baseline)
        main_score = run["results"]["MA + Great Deluge"]["evaluation"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Fitness", f"{main_score.fitness:,.2f}",
                  f"{main_score.fitness - baseline_score.fitness:,.2f} vs baseline", delta_color="inverse")
        c2.metric("Travel", f"{main_score.travel_distance:,.2f}",
                  f"{main_score.travel_distance - baseline_score.travel_distance:,.2f} vs baseline",
                  delta_color="inverse")
        c3.metric("Streak violations", main_score.streak_violations,
                  main_score.streak_violations - baseline_score.streak_violations, delta_color="inverse")
        c4.metric("Evaluations used", f"{run['results']['MA + Great Deluge']['fitness_evaluations']:,}")

        rows = [summary_row("Baseline (circle method)", baseline_score, None,
                            F.is_valid(problem_run.schedule_table(baseline)))]
        for label, result in run["results"].items():
            rows.append(summary_row(label, result["evaluation"], result,
                                    F.is_valid(problem_run.schedule_table(result["best_chromosome"]))))
        summary = pd.DataFrame(rows).set_index("Method")
        st.subheader("Comparison")
        st.dataframe(summary, use_container_width=True)

        st.subheader("Convergence")
        history = pd.concat([history_frame(label, r) for label, r in run["results"].items()])
        measure = st.radio("Plot", ["best_fitness", "travel"], horizontal=True,
                           format_func=lambda m: "Best fitness" if m == "best_fitness" else "Travel of the best")
        chart = (alt.Chart(history).mark_line()
                 .encode(x=alt.X("generation:Q", title="Generation"),
                         y=alt.Y(f"{measure}:Q", title=measure.replace("_", " "), scale=alt.Scale(zero=False)),
                         color="Method:N", tooltip=["Method", "generation", measure])
                 .properties(height=320))
        st.altair_chart(chart, use_container_width=True)
        st.caption("Both runs stop on the same evaluation budget. The MA spends 1 + L evaluations "
                   "on every child, so it completes far fewer generations than the GA.")

        d1, d2 = st.columns(2)
        d1.download_button("Download comparison (CSV)", summary.to_csv().encode("utf-8"),
                           "comparison.csv", "text/csv", use_container_width=True)
        d2.download_button("Download schedules and histories (JSON)",
                           export_json(problem_run, baseline_score, run["results"]).encode("utf-8"),
                           "results.json", "application/json", use_container_width=True)

with tab_schedule:
    if not run:
        st.info("Run the algorithm to see its schedule.")
    else:
        problem_run = run["problem"]
        choices = list(run["results"]) + ["Baseline (circle method)"]
        picked = st.selectbox("Schedule of", choices)
        chromosome = (problem_run.baseline() if picked.startswith("Baseline")
                      else run["results"][picked]["best_chromosome"])
        frame, too_long = schedule_frame(problem_run, chromosome)
        valid = F.is_valid(problem_run.schedule_table(chromosome))
        if valid:
            st.success("The checker accepts this schedule: one game per team per round, every fixture "
                       "played once at home and once away, second half mirrors the first.")
        else:
            st.error("The checker rejects this schedule.")
        st.markdown("🟩 `v X` home against X  ·  🟧 `@ X` away at X  ·  🟥 game that makes a streak too long")
        st.dataframe(styled_schedule(frame, too_long), use_container_width=True)
        st.download_button("Download this schedule (CSV)", frame.to_csv().encode("utf-8"),
                           "schedule.csv", "text/csv")

with tab_deluge:
    st.markdown(
        "Great Deluge improves each child of the GA. It sets a **water level** 10% above the child's "
        "fitness, then lowers it in equal steps to 90% of it. A neighbour is **accepted when its fitness "
        "is at or below the level**, even if it is worse than the current one. It returns the best "
        "solution it saw, so a child never comes back worse.")
    t1, t2 = st.columns([1, 3])
    trace_steps = t1.number_input("Steps L", 1, 100, int(local_steps), key="trace_steps")
    trace_seed = t1.number_input("Seed", 0, 1_000_000, 0, key="trace_seed")
    trace = trace_great_deluge(problem, int(trace_steps), int(trace_seed))
    t1.metric("Child in", f"{trace['start'].fitness:,.2f}")
    t1.metric("Child out", f"{trace['best'].fitness:,.2f}",
              f"{trace['best'].fitness - trace['start'].fitness:,.2f}", delta_color="inverse")

    steps = pd.DataFrame({
        "Step": range(1, len(trace["candidates"]) + 1),
        "Water level": trace["levels"],
        "Candidate fitness": [c.fitness for c in trace["candidates"]],
        "Accepted": ["yes" if a else "no" for a in trace["accepted"]],
    })
    level_line = alt.Chart(steps).mark_line(strokeDash=[6, 4], color="#4c78a8").encode(
        x=alt.X("Step:Q"), y=alt.Y("Water level:Q", title="Fitness", scale=alt.Scale(zero=False)))
    points = alt.Chart(steps).mark_circle(size=110).encode(
        x="Step:Q", y="Candidate fitness:Q",
        color=alt.Color("Accepted:N", scale=alt.Scale(domain=["yes", "no"], range=["#2ea043", "#da3633"])),
        tooltip=["Step", "Water level", "Candidate fitness", "Accepted"])
    start_rule = alt.Chart(pd.DataFrame({"y": [trace["start"].fitness]})).mark_rule(color="gray").encode(y="y:Q")
    t2.altair_chart((level_line + points + start_rule).properties(height=340), use_container_width=True)
    t2.caption("Dashed line: water level. Grey line: the child's starting fitness. "
               "Points above the dashed line are rejected. Points with a huge fitness break the streak rule.")
    st.dataframe(steps.set_index("Step"), use_container_width=True)

with tab_league:
    st.write(f"**{problem.n} teams**, {2 * (problem.n - 1)} rounds, max streak {problem.max_streak}, "
             f"penalty weight λ = {problem.penalty_weight:,.0f}")
    st.dataframe(pd.DataFrame(problem.distances, index=problem.teams, columns=problem.teams),
                 use_container_width=True)
