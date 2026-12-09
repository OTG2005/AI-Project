"""Draw the report figures from the experiment results (needs matplotlib, as in Lab 7).

Run from the repository root after experiments/run_experiments.py main and memory:
    python experiments/plot_results.py
Reads results/experiments.csv, results/memory.csv and results/histories.json;
writes results/figures/*.png and results/figures/summary.json (mean, std. dev. and best per
family, n and algorithm).
"""
import csv
import json
import statistics as st
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pathlib import Path

RES = str(Path(__file__).resolve().parent.parent / "results") + "/"
OUT = RES + "figures/"
Path(OUT).mkdir(parents=True, exist_ok=True)
ALGS = ["ga", "sa", "tabu", "hill", "great_deluge", "vns"]
LABEL = {"ga": "GA", "sa": "MA+SA", "tabu": "MA+Tabu", "hill": "MA+Hill",
         "great_deluge": "MA+Great deluge", "vns": "MA+VNS"}
COLOR = {"ga": "#1f4e79", "sa": "#c55a11", "tabu": "#548235", "hill": "#7030a0",
         "great_deluge": "#bf9000", "vns": "#2e9fb5"}
MARK = {"ga": "o", "sa": "s", "tabu": "^", "hill": "D", "great_deluge": "v", "vns": "P"}

rows = list(csv.DictReader(open(RES + "experiments.csv", encoding="utf-8")))
mem = {(r["family"], int(r["n"]), r["algorithm"]): float(r["peak_mb"])
       for r in csv.DictReader(open(RES + "memory.csv", encoding="utf-8"))}
hist = json.load(open(RES + "histories.json", encoding="utf-8"))

groups = defaultdict(list)
for r in rows:
    groups[(r["family"], int(r["n"]), r["algorithm"])].append(r)

summary = {}
for key, rs in groups.items():
    t = [float(r["time_ms"]) for r in rs]
    tr = [float(r["travel"]) for r in rs]
    fit = [float(r["fitness"]) for r in rs]
    viol = [int(r["violations"]) for r in rs]
    summary["|".join(map(str, key))] = {
        "family": key[0], "n": key[1], "alg": key[2], "runs": len(rs),
        "time_mean": st.mean(t), "time_sd": st.stdev(t),
        "travel_mean": st.mean(tr), "travel_sd": st.stdev(tr), "travel_best": min(tr),
        "fit_mean": st.mean(fit), "fit_sd": st.stdev(fit), "fit_best": min(fit),
        "success": 100 * sum(v == 0 for v in viol) / len(viol),
        "viol_mean": st.mean(viol),
        "evals_mean": st.mean(int(r["evaluations"]) for r in rs),
        "gens_mean": st.mean(int(r["generations"]) for r in rs),
        "valid": all(r["valid_schedule"] == "True" for r in rs),
        "rescored": all(r["rescored_equal"] == "True" for r in rs),
        "mem_mb": mem.get(key),
    }
with open(OUT + "summary.json", "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=1)

SIZES = [6, 10, 14, 18]


def series(family, field, alg):
    return [summary[f"{family}|{n}|{alg}"][field] for n in SIZES]


def style(ax, title, ylabel, logy=False):
    ax.set_title(title, fontsize=11)
    ax.set_xlabel("number of teams n")
    ax.set_ylabel(ylabel)
    ax.set_xticks(SIZES)
    ax.grid(alpha=0.3)
    if logy:
        ax.set_yscale("log")


def two_panel(field, ylabel, fname, logy=False, transform=None):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, fam in zip(axes, ["CON", "CIRC"]):
        for a in ALGS:
            ys = series(fam, field, a)
            if transform:
                ys = transform(fam, a, ys)
            ax.plot(SIZES, ys, marker=MARK[a], color=COLOR[a], label=LABEL[a], lw=1.6)
        style(ax, f"{fam} instances", ylabel, logy)
    axes[0].legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT + fname, dpi=160, bbox_inches="tight")
    plt.close(fig)


two_panel("time_mean", "mean run time (ms), log scale", "chart_time.png", logy=True)


def gap(fam, a, ys):
    out = []
    for n, y in zip(SIZES, ys):
        best = min(summary[f"{fam}|{n}|{b}"]["fit_mean"] for b in ALGS)
        out.append(100 * (y - best) / best)
    return out


two_panel("fit_mean", "mean fitness, % above the best algorithm", "chart_quality.png", transform=gap)
two_panel("mem_mb", "peak memory (MB, tracemalloc)", "chart_memory.png")
two_panel("success", "runs with 0 streak violations (%)", "chart_success.png")

fig, axes = plt.subplots(2, 2, figsize=(11, 7.6))
for col, inst in enumerate(["CON18", "CIRC18"]):
    for a in ALGS:
        h = hist[f"{inst}|{a}"]
        xs = [e for e, _ in h]; ys = [f for _, f in h]
        axes[0][col].plot(xs, ys, color=COLOR[a], label=LABEL[a], lw=1.5)
        zx = [x for x, y in zip(xs, ys) if x >= 15000]; zy = [y for x, y in zip(xs, ys) if x >= 15000]
        axes[1][col].plot(zx, zy, color=COLOR[a], label=LABEL[a], lw=1.5)
    lo = min(hist[f"{inst}|{a}"][-1][1] for a in ALGS)
    axes[1][col].set_ylim(lo * 0.995, lo * 1.06)
    axes[0][col].set_yscale("log")
    axes[0][col].set_title(f"{inst}, seed 0: whole run (log scale)", fontsize=11)
    axes[1][col].set_title(f"{inst}, seed 0: after 15,000 evaluations", fontsize=11)
    for r in range(2):
        axes[r][col].set_xlabel("fitness evaluations used")
        axes[r][col].set_ylabel("best fitness so far")
        axes[r][col].grid(alpha=0.3)
axes[0][0].legend(fontsize=8.5)
fig.tight_layout()
fig.savefig(OUT + "chart_convergence.png", dpi=160, bbox_inches="tight")
print("charts done;", len(rows), "runs")
