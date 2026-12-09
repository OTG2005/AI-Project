"""Tests for the Streamlit GUI (gui/app.py), using Streamlit's own AppTest runner.

Run from the repository root (needs the packages in requirements.txt):
    python tests/test_gui.py
"""
import csv
import importlib.util
import io
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
FAILURES = []


def check(what, got, expected):
    if got == expected:
        print("PASS ", what)
    else:
        print("FAIL ", what, "-> got", got, "but expected", expected)
        FAILURES.append(what)


def main():
    try:
        from streamlit.testing.v1 import AppTest
    except ImportError:
        print("SKIPPED: streamlit is not installed (pip install -r requirements.txt)")
        return 0
    app_path = os.path.join(ROOT, "gui", "app.py")
    at = AppTest.from_file(app_path, default_timeout=180).run()
    check("the app starts without an error", [e.value for e in at.exception], [])
    check("a generated 10-team league is ready", any("10 teams" in s.value for s in at.success), True)

    budget = [n for n in at.number_input if n.label.startswith("Evaluation budget")][0]
    budget.set_value(3000).run()
    [b for b in at.button if b.label.startswith("Run MA")][0].click().run()
    check("single run: no error", [e.value for e in at.exception], [])
    metrics = {m.label: m.value for m in at.metric}
    check("single run: the six result numbers are shown",
          {"Fitness f", "Travel", "Streak violations", "Venue conflicts", "Evaluations", "Time"} <= set(metrics), True)
    check("single run: the checker confirms the schedule", any(s.value.startswith("Checked") for s in at.success), True)

    [b for b in at.button if b.label == "Run the comparison"][0].click().run()
    check("comparison: no error", [e.value for e in at.exception], [])
    check("comparison: the best algorithm is named", any("Lowest fitness" in m.value for m in at.markdown), True)
    check("export: five download buttons after a run and a comparison", len(at.get("download_button")), 5)

    at.radio[0].set_value("Example file").run()
    check("example file: AV10 league with venue availability loads",
          any(s.value.startswith("League ready: AV10") for s in at.success), True)

    spec = importlib.util.spec_from_file_location("gui_app", app_path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    F = app.F
    P = F.load_problem(os.path.join(ROOT, "data", "examples", "avail10.json"), 0)
    settings = dict(population=20, elites=3, crossover=0.9, mutation=0.5, budget=3000,
                    generations=10**6, stall=10**6, seed=0, local_steps=8, hill_samples=5, hill_sideways=2)
    result = app.run_algorithm(P, "sa", settings)
    rows = list(csv.DictReader(io.StringIO(app.schedule_csv(P, result["best_chromosome"]))))
    index = {team: i for i, team in enumerate(P.teams)}
    rounds = [[] for _ in range(2 * (P.n - 1))]
    for row in rows:
        rounds[int(row["round"]) - 1].append((index[row["home"]], index[row["away"]]))
    check("exported schedule CSV: one row per game (90)", len(rows), P.n * (P.n - 1))
    check("exported schedule CSV: rebuilt schedule passes the checker", F.is_valid(F.rounds_to_table(rounds, P.n)), True)
    check("exported schedule CSV: flagged venue conflicts match the fitness",
          sum(row["home venue unavailable"] == "yes" for row in rows), result["evaluation"].venue_conflicts)

    print(f"\n{'ALL PASSED' if not FAILURES else f'{len(FAILURES)} FAILED'}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
