"""Streamlit GUI for the Sports Scheduler (template sections 2.2 and 5.5).

Run from the repository root (so Streamlit also picks up .streamlit/config.toml, the calm theme):
    streamlit run gui/app.py

The GUI holds no algorithm code: it only calls sports_tournament_algorithms_Code.py.
Tabs: 1 League, 2 Algorithm, 3 Run and results, 4 Compare, 5 Export.

Layout follows the 12 principles of design (contrast, balance, emphasis, proportion, hierarchy,
repetition, rhythm, pattern, white space, movement, variety, unity):
  * one calm palette (below and in .streamlit/config.toml) is used everywhere (unity, repetition);
  * every tab has the same shape: a heading, a one-line hint, then bordered cards (pattern, rhythm);
  * the controls sit in a narrow card on the left and the output on the right (balance);
  * the key numbers are large metrics, details go into expanders and captions (hierarchy, emphasis);
  * a status strip at the top reads left to right: league -> algorithm -> result (movement).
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

# ---------------------------------------------------------------------------------------
# Calm palette, shared by the theme file, the charts and the small amount of CSS below
# ---------------------------------------------------------------------------------------
INK, MUTED, BACKGROUND, CARD, LINE = "#2e3b40", "#6b7b80", "#f5f7f4", "#ffffff", "#d5ded8"
ACCENT = "#3f7d78"
COLOURS = {"ga": "#5b7c99", "sa": "#c98b6b", "tabu": "#7fa087", "hill": "#9a85b0",
           "great_deluge": "#bfa35f", "vns": "#5fa3a6"}
SCHEDULE_PALETTE = {"home": "#8fb3cc", "away": "#ecd1ae", "text_home": INK, "text_away": INK,
                    "gap": CARD, "conflict": "#c0645a", "blocked": MUTED, "streak": INK,
                    "mirror": MUTED}
DESCRIPTIONS = {
    "ga": "Selection, order crossover and mutation only (Lab 7).",
    "sa": "GA, then every child is improved by a short simulated-annealing run (Lab 7, memetic note).",
    "hill": "GA, then every child is improved by sampled first-improvement hill climbing (Labs 5 and 7).",
    "tabu": "GA, then a short tabu search on every child. Not covered in the labs.",
    "great_deluge": "GA, then a short great-deluge search on every child. Not covered in the labs.",
    "vns": "GA, then variable neighbourhood search on every child. Not covered in the labs.",
}

plt.rcParams.update({
    "figure.facecolor": CARD, "axes.facecolor": CARD, "savefig.facecolor": CARD,
    "axes.edgecolor": LINE, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": INK,
    "grid.color": LINE, "font.size": 9,
})

CSS = f"""
<style>
  .block-container {{ padding-top: 2.2rem; max-width: 1250px; }}
  h1 {{ font-weight: 650; letter-spacing: -0.01em; }}
  .subtitle {{ color: {MUTED}; margin-top: -0.6rem; margin-bottom: 1.2rem; }}
  .step {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 0.6rem;
           padding: 0.7rem 1rem; height: 100%; }}
  .step .label {{ color: {MUTED}; font-size: 0.78rem; text-transform: uppercase;
                  letter-spacing: 0.06em; }}
  .step .value {{ color: {INK}; font-weight: 600; font-size: 1.02rem; }}
  .step.done {{ border-left: 4px solid {ACCENT}; }}
  .step.todo {{ border-left: 4px solid {LINE}; }}
  .hint {{ color: {MUTED}; margin-top: -0.4rem; margin-bottom: 0.8rem; }}
  button[data-baseweb="tab"] p {{ font-size: 0.98rem; }}
</style>
"""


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


def schedule_figure(problem, chromosome, title: str):
    return F.schedule_chart(problem, chromosome, title, palette=SCHEDULE_PALETTE)


def convergence_figure(results: list[dict], width: float = 8):
    fig, ax = plt.subplots(figsize=(width, 3.4))
    for result in results:
        xs = [h["evaluations"] for h in result["history"]]
        ys = [h["best_fitness"] for h in result["history"]]
        ax.plot(xs, ys, color=COLOURS[result["name"]], label=LABELS[result["name"]], lw=2)
    ax.set_yscale("log")
    ax.set_xlabel("fitness evaluations used")
    ax.set_ylabel("best fitness so far (log)")
    ax.grid(alpha=0.7, linewidth=0.6)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=8, frameon=False)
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


def heading(title: str, hint: str) -> None:
    """Same opening for every tab: a heading and one muted line saying what to do (repetition)."""
    st.subheader(title)
    st.markdown(f"<div class='hint'>{hint}</div>", unsafe_allow_html=True)


def step_card(column, label: str, value: str, done: bool) -> None:
    column.markdown(f"<div class='step {'done' if done else 'todo'}'><div class='label'>{label}</div>"
                    f"<div class='value'>{value}</div></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------------------
st.set_page_config(page_title="Sports Scheduler", page_icon="📅", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("Sports Scheduler")
st.markdown("<div class='subtitle'>Mirrored double round-robin leagues scheduled by a Genetic Algorithm "
            "and a Memetic Algorithm · Group 36, 26CSCI05I Logic and Artificial Intelligence</div>",
            unsafe_allow_html=True)
state = st.session_state
status_strip = st.empty()          # filled at the end of the script, once every tab has run

tab_league, tab_algorithm, tab_run, tab_compare, tab_export = st.tabs(
    ["1 · League", "2 · Algorithm", "3 · Run and results", "4 · Compare", "5 · Export"])

# 1. League ------------------------------------------------------------------------------
with tab_league:
    heading("Choose the league", "Generate a league, pick an example file, or upload your own JSON file.")
    left, right = st.columns([1, 2], gap="large")
    data, error = None, None
    with left, st.container(border=True):
        source = st.radio("League source", ["Generate", "Example file", "Upload a JSON file"])
        if source == "Generate":
            n = st.number_input("Number of teams (even, at least 4)", 4, 30, 10, step=2)
            kind = st.selectbox("Distances", ["Circular (teams on a circle)", "Constant (every pair 1 apart)"])
            streak = st.number_input("Longest allowed home or away run", 1, 10, 3)
            data = generated_league(int(n), kind)
            data["max_streak"] = int(streak)
        elif source == "Example file":
            files = sorted((ROOT / "data" / "examples").glob("*.json")) + sorted(
                (ROOT / "data" / "benchmarks" / "nl").glob("*.json"), key=lambda p: int(p.stem[2:]))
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
    with right:
        if error:
            st.error(error)
        if "problem" in state:
            problem = state.problem
            st.success(f"League ready: {state.league_name}: {problem.n} teams, {2 * (problem.n - 1)} rounds, "
                       f"{problem.n * (problem.n - 1)} games.")
            with st.container(border=True):
                m = st.columns(4)
                m[0].metric("Teams", problem.n)
                m[1].metric("Rounds", 2 * (problem.n - 1))
                m[2].metric("Longest run allowed", problem.max_streak)
                m[3].metric("Penalty λ", f"{problem.penalty_weight:g}")
            with st.expander("Distance matrix", expanded=problem.n <= 10):
                st.dataframe([{"team": name, **{other: problem.distances[i][j]
                                                for j, other in enumerate(problem.teams)}}
                              for i, name in enumerate(problem.teams)], hide_index=True)
            if problem.unavailable:
                with st.expander(f"Unavailable venues ({len(problem.unavailable)})"):
                    st.caption("A home game in one of these rounds is a venue conflict.")
                    st.dataframe([{"team": problem.teams[t], "round": r + 1}
                                  for t, r in sorted(problem.unavailable)], hide_index=True)

# 2. Algorithm ---------------------------------------------------------------------------
with tab_algorithm:
    heading("Choose the algorithm and its parameters",
            "The defaults match the report's experiments, except a smaller budget (20,000 instead of "
            "50,000 evaluations) so a run finishes quickly.")
    with st.container(border=True):
        algorithm = st.selectbox("Algorithm", list(LABELS), format_func=LABELS.get, index=1)
        st.caption(DESCRIPTIONS[algorithm])
    ga_card, stop_card, ls_card = st.columns(3, gap="medium")
    with ga_card, st.container(border=True):
        st.markdown("**Genetic algorithm**")
        population = st.number_input("Population size P", 4, 200, 20)
        elites = st.number_input("Elites E", 1, 20, 3)
        crossover = st.slider("Crossover rate pc", 0.0, 1.0, 0.9, 0.05)
        mutation = st.slider("Mutation rate pm", 0.0, 1.0, 0.5, 0.05)
    with stop_card, st.container(border=True):
        st.markdown("**Stopping rules and seed**")
        budget = st.number_input("Evaluation budget (stops the run)", 100, 500_000, 20_000, step=1000)
        generations = st.number_input("Maximum generations", 1, 1_000_000, 100_000)
        stall = st.number_input("Stop after this many generations without improvement", 1, 1_000_000, 100_000)
        seed = st.number_input("Random seed", 0, 10**6, 0)
    with ls_card, st.container(border=True):
        st.markdown("**Local search (MA only)**")
        local_steps, hill_samples, hill_sideways = 8, 5, 2
        if algorithm == "ga":
            st.caption("The plain GA has no local search, so there is nothing to set here.")
        else:
            local_steps = st.number_input("Local-search steps L", 1, 100, 8)
        if algorithm == "hill":
            hill_samples = st.number_input("Neighbours sampled per step K", 1, 50, 5)
            hill_sideways = st.number_input("Sideways moves allowed S", 0, 20, 2)
    settings = {"population": population, "elites": elites, "crossover": crossover, "mutation": mutation,
                "budget": budget, "generations": generations, "stall": stall, "seed": seed,
                "local_steps": local_steps, "hill_samples": hill_samples, "hill_sideways": hill_sideways}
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
    heading("Run and results", "Run the algorithm chosen in tab 2 on the league chosen in tab 1.")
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
        if result["valid"]:
            st.success("Checked: every team plays once per round, every fixture is played once at each venue, "
                       "and the second half mirrors the first.")
        else:
            st.error("The schedule checker found problems: " + "; ".join(result["errors"]))
        with st.container(border=True):
            cols = st.columns(6)
            cols[0].metric("Fitness f", f"{score.fitness:g}", f"{score.fitness - baseline.fitness:g} vs baseline",
                           delta_color="inverse")
            cols[1].metric("Travel", f"{score.travel_distance:g}")
            cols[2].metric("Streak violations", score.streak_violations)
            cols[3].metric("Venue conflicts", score.venue_conflicts)
            cols[4].metric("Evaluations", f"{result['fitness_evaluations']:,}")
            cols[5].metric("Time", f"{result['execution_seconds']:.2f} s")
            st.caption(baseline_text(problem))
        with st.container(border=True):
            st.markdown("**Schedule**")
            st.caption("Blue = home, sand = away; each cell names the opponent. Dashed line: start of the "
                       "mirrored second half. A dot marks a game that makes a run too long.")
            st.pyplot(schedule_figure(problem, result["best_chromosome"],
                                      f"{LABELS[result['name']]}: travel {score.travel_distance:g}"))
            with st.expander("Schedule as text"):
                st.code(F.format_schedule(problem.schedule_table(result["best_chromosome"]), problem.teams))
        chart, details = st.columns([3, 2], gap="medium")
        with chart, st.container(border=True):
            st.markdown("**Convergence**")
            st.pyplot(convergence_figure([result]))
        with details, st.container(border=True):
            st.markdown("**Run details**")
            row = score_row(LABELS[result["name"]], score, result)
            st.dataframe([{"measure": k, "value": f"{v:g}" if isinstance(v, float) else str(v)}
                          for k, v in row.items()], hide_index=True)

# 4. Compare -----------------------------------------------------------------------------
with tab_compare:
    heading("GA and MA side by side",
            "Every algorithm gets the same league, parameters, seed and evaluation budget (tab 2).")
    with st.container(border=True):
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
            progress.empty()
            state.compare_results, state.compare_problem = results, state.problem
    if "compare_results" in state:
        results, problem = state.compare_results, state.compare_problem
        best = min(results, key=lambda r: r["evaluation"].fitness)
        with st.container(border=True):
            st.markdown(f"Lowest fitness: **{LABELS[best['name']]}** (f = {best['evaluation'].fitness:g}).")
            st.dataframe([score_row(LABELS[r["name"]], r["evaluation"], r) for r in results], hide_index=True)
            st.caption(baseline_text(problem))
        with st.container(border=True):
            st.markdown("**Convergence**")
            st.pyplot(convergence_figure(results, width=12))
        columns = st.columns(2, gap="medium")
        for i, result in enumerate(results):
            with columns[i % 2], st.container(border=True):
                st.pyplot(schedule_figure(problem, result["best_chromosome"],
                                          f"{LABELS[result['name']]}: travel "
                                          f"{result['evaluation'].travel_distance:g}"))

# 5. Export ------------------------------------------------------------------------------
with tab_export:
    heading("Export", "Download the schedules, the result tables and the chart.")
    single, compared = st.columns(2, gap="medium")
    exported = False
    if "run_result" in state:
        result, problem = state.run_result, state.run_problem
        exported = True
        with single, st.container(border=True):
            st.markdown(f"**Last single run** · {LABELS[result['name']]}")
            st.download_button("Schedule (CSV)", schedule_csv(problem, result["best_chromosome"]),
                               f"schedule_{result['name']}.csv", "text/csv", width="stretch")
            st.download_button("Results (CSV)",
                               results_csv([score_row(LABELS[result["name"]], result["evaluation"], result)]),
                               f"results_{result['name']}.csv", "text/csv", width="stretch")
            figure = schedule_figure(problem, result["best_chromosome"], LABELS[result["name"]])
            image = io.BytesIO()
            figure.savefig(image, format="png", dpi=150)
            st.download_button("Schedule chart (PNG)", image.getvalue(), f"schedule_{result['name']}.png",
                               "image/png", width="stretch")
    if "compare_results" in state:
        results, problem = state.compare_results, state.compare_problem
        exported = True
        with compared, st.container(border=True):
            st.markdown(f"**Last comparison** · {len(results)} algorithms")
            rows = [score_row(LABELS[r["name"]], r["evaluation"], r) for r in results]
            st.download_button("Comparison results (CSV)", results_csv(rows), "comparison.csv", "text/csv",
                               width="stretch")
            all_schedules = "".join(f"# {LABELS[r['name']]}\n" + schedule_csv(problem, r["best_chromosome"])
                                    for r in results)
            st.download_button("All compared schedules (CSV)", all_schedules, "comparison_schedules.csv",
                               "text/csv", width="stretch")
    if not exported:
        st.info("Run an algorithm (tab 3) or a comparison (tab 4) first.")

# Status strip (top of the page): league -> algorithm -> last result -------------------------
with status_strip.container():
    s1, s2, s3 = st.columns(3, gap="small")
    if "problem" in state:
        step_card(s1, "1 · League", f"{state.league_name.split(':')[0]} · {state.problem.n} teams", True)
    else:
        step_card(s1, "1 · League", "not chosen yet", False)
    step_card(s2, "2 · Algorithm", LABELS[state.algorithm], True)
    if "run_result" in state:
        last = state.run_result["evaluation"]
        verdict = "feasible" if last.feasible else f"{last.streak_violations + last.venue_conflicts} penalties"
        step_card(s3, "3 · Last result", f"travel {last.travel_distance:g} · {verdict}", True)
    else:
        step_card(s3, "3 · Last result", "no run yet", False)
    st.write("")
