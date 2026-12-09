"""Numbers for the report after the 10-seed, NL and availability runs. Writes report/build/data/extra.json."""
import csv
import itertools
import json
import statistics as st
from collections import defaultdict

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
BUILD = ROOT / "report" / "build"
RES = str(ROOT / "results" / "csv") + "/"
OUT = str(BUILD / "data") + "/"
ALGS = ["ga", "sa", "tabu", "hill", "great_deluge", "vns"]


def load(name):
    g = defaultdict(list)
    for r in csv.DictReader(open(RES + name, encoding="utf-8")):
        g[(r["family"], int(r["n"]), r["algorithm"])].append(r)
    return g


def perm_p(a, b):
    """Two-sided exact permutation test on the difference of means, all C(len, len(a)) splits."""
    pool = a + b
    k = len(a)
    total = sum(pool)
    obs = abs(sum(a) / k - sum(b) / len(b))
    count = n = 0
    for idx in itertools.combinations(range(len(pool)), k):
        s = sum(pool[i] for i in idx)
        d = abs(s / k - (total - s) / len(b))
        count += d >= obs - 1e-9
        n += 1
    return count / n


extra = {}
main = load("experiments.csv")
print("main runs", sum(len(v) for v in main.values()),
      "valid", all(r["valid_schedule"] == "True" for v in main.values() for r in v),
      "rescored", all(r["rescored_equal"] == "True" for v in main.values() for r in v),
      "viol", sum(int(r["violations"]) for v in main.values() for r in v),
      "evals range", min(int(r["evaluations"]) for v in main.values() for r in v),
      max(int(r["evaluations"]) for v in main.values() for r in v))
tests = []
for fam in ("CON", "CIRC"):
    for n in ([6, 10, 14, 16, 18] if fam == "CON" else [6, 10, 14, 18]):
        ga = [float(r["travel"]) for r in sorted(main[(fam, n, "ga")], key=lambda r: int(r["seed"]))]
        sa = [float(r["travel"]) for r in sorted(main[(fam, n, "sa")], key=lambda r: int(r["seed"]))]
        p = perm_p(ga, sa)
        tests.append([f"{fam}{n}", st.mean(ga), st.mean(sa), p])
        print(f"{fam}{n:<3} GA {st.mean(ga):8.1f}  SA {st.mean(sa):8.1f}  diff {st.mean(ga)-st.mean(sa):7.1f} "
              f"({100*(st.mean(ga)-st.mean(sa))/st.mean(sa):5.1f}%)  p={p:.4f}")
        row = []
        for a in ALGS:
            row.append((a, st.mean(float(r["fitness"]) for r in main[(fam, n, a)])))
        best = min(v for _, v in row)
        print("      ", "  ".join(f"{a}:{v:.1f}({100*(v-best)/best:.1f}%)" for a, v in row))
extra["tests"] = tests

nl = load("nl_benchmarks.csv")
ref = {n: json.load(open(ROOT / "data" / "benchmarks" / "nl" / f"NL{n}.json"))["best_known_mirrored"] for n in range(4, 17, 2)}
nl_rows = {}
print("\nNL runs", sum(len(v) for v in nl.values()),
      "valid", all(r["valid_schedule"] == "True" for v in nl.values() for r in v),
      "viol", sum(int(r["violations"]) for v in nl.values() for r in v))
for n in range(4, 17, 2):
    line = {}
    for a in ALGS:
        rs = nl[("NL", n, a)]
        tr = [float(r["travel"]) for r in rs]
        feas = all(r["violations"] == "0" for r in rs)
        line[a] = {"mean": st.mean(tr), "best": min(tr), "sd": st.stdev(tr), "feasible": feas,
                   "time": st.mean(float(r["time_ms"]) for r in rs)}
    nl_rows[n] = {"best_known": ref[n], "algs": line}
    print(f"NL{n:<3} BKS {ref[n]:7}  " + "  ".join(
        f"{a}: {v['mean']:.0f} best {v['best']:.0f} ({100*(v['best']-ref[n])/ref[n]:.1f}%)" for a, v in line.items()))
extra["nl"] = nl_rows
for a in ALGS:
    ga = [float(r["travel"]) for r in nl[("NL", 16, a)]]

av = load("availability.csv")
av_rows = {}
for a in ALGS:
    rs = av[("AV", 10, a)]
    feas = [r for r in rs if r["violations"] == "0" and r["venue_conflicts"] == "0"]
    av_rows[a] = {"feasible": len(feas), "conflicts_mean": st.mean(int(r["venue_conflicts"]) for r in rs),
                  "conflicts_max": max(int(r["venue_conflicts"]) for r in rs),
                  "travel_mean": st.mean(float(r["travel"]) for r in rs),
                  "feasible_travel_mean": st.mean(float(r["travel"]) for r in feas) if feas else None,
                  "feasible_travel_best": min(float(r["travel"]) for r in feas) if feas else None,
                  "fit_mean": st.mean(float(r["fitness"]) for r in rs),
                  "time": st.mean(float(r["time_ms"]) for r in rs)}
    print(a, av_rows[a])
extra["av"] = av_rows
json.dump(extra, open(OUT + "extra.json", "w"), indent=1)
