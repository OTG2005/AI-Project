import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

BLUE, BLUE_E = "#DAE6F5", "#3B4A6B"
GREEN = "#CDE7CC"
YELLOW = "#FFF2C4"
ORANGE, ORANGE_E = "#FFD9B3", "#B35900"
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
BUILD = ROOT / "report" / "build"
OUT = str(ROOT / "report" / "figures" / "diagrams") + "/"


def box(ax, x, y, w, h, text, fill=BLUE, edge=BLUE_E, round_=False, lw=1.3, fs=9.5):
    style = "round,pad=0.02,rounding_size=0.25" if round_ else "square,pad=0.0"
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style,
                                facecolor=fill, edgecolor=edge, linewidth=lw))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, family="DejaVu Sans")


def diamond(ax, x, y, w, h, text, fs=9.5):
    ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)],
                         closed=True, facecolor=YELLOW, edgecolor=BLUE_E, linewidth=1.3))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, family="DejaVu Sans")


def arrow(ax, pts, label=None, label_at=None):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=BLUE_E, lw=1.2)
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>", color=BLUE_E, lw=1.2))
    if label:
        lx, ly = label_at
        ax.text(lx, ly, label, fontsize=9, family="DejaVu Sans")


def hill_flowchart():
    fig, ax = plt.subplots(figsize=(8.2, 11.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 15); ax.axis("off")
    box(ax, 4, 14.4, 2.2, 0.6, "Start: child C, f(C)", GREEN, round_=True)
    box(ax, 4, 13.3, 5.4, 0.8, "current ← copy of C;  sideways_left ← S\n"
        "moves ← {H/A flip, round swap} (+ team swap if distances differ)")
    diamond(ax, 4, 11.9, 4.6, 1.2, "steps taken\n< L ?")
    box(ax, 8.4, 11.9, 2.6, 0.7, "Return current", GREEN, round_=True)
    box(ax, 4, 10.5, 4.6, 0.6, "best_candidate ← none;  k ← 0")
    diamond(ax, 4, 9.25, 4.0, 1.1, "k < K samples ?")
    box(ax, 4, 7.95, 5.4, 0.8, "candidate ← random move on current\n"
        "evaluate candidate (one fitness call);  k ← k + 1")
    box(ax, 4, 6.75, 5.4, 0.6, "keep candidate if it is the best of this step")
    diamond(ax, 4, 5.45, 5.0, 1.2, "first-improvement on and\nbest < f(current) ?")
    diamond(ax, 4, 3.75, 4.4, 1.1, "best < f(current) ?")
    box(ax, 8.3, 3.75, 2.9, 0.8, "current ← best\n(uphill move)")
    diamond(ax, 4, 2.2, 5.0, 1.2, "best = f(current) and\nsideways_left > 0 ?")
    box(ax, 8.3, 2.2, 2.9, 0.8, "current ← best\nsideways_left − 1")
    box(ax, 4, 0.65, 3.2, 0.6, "Stuck: return current", GREEN, round_=True)
    arrow(ax, [(4, 14.1), (4, 13.7)])
    arrow(ax, [(4, 12.9), (4, 12.5)])
    arrow(ax, [(6.3, 11.9), (7.1, 11.9)], "no", (6.45, 12.05))
    arrow(ax, [(4, 11.3), (4, 10.8)], "yes", (4.15, 11.0))
    arrow(ax, [(4, 10.2), (4, 9.8)])
    arrow(ax, [(4, 8.7), (4, 8.35)], "yes", (4.15, 8.45))
    arrow(ax, [(4, 7.55), (4, 7.05)])
    arrow(ax, [(4, 6.45), (4, 6.05)])
    arrow(ax, [(1.5, 5.45), (0.6, 5.45), (0.6, 9.25), (2.0, 9.25)], "no", (0.95, 5.6))
    arrow(ax, [(6.0, 9.25), (6.9, 9.25), (6.9, 4.55), (4.0, 4.55), (4.0, 4.3)], "no", (6.15, 9.4))
    ax.plot([6.5, 6.9], [5.45, 5.45], color=BLUE_E, lw=1.2); ax.text(6.55, 5.6, "yes", fontsize=9)
    arrow(ax, [(6.2, 3.75), (6.85, 3.75)], "yes", (6.25, 3.9))
    arrow(ax, [(4, 3.2), (4, 2.8)], "no", (4.15, 2.9))
    arrow(ax, [(6.5, 2.2), (6.85, 2.2)], "yes", (6.5, 2.35))
    arrow(ax, [(4, 1.6), (4, 0.95)], "no", (4.15, 1.2))
    arrow(ax, [(9.75, 3.75), (9.9, 3.75), (9.9, 12.7), (4.05, 12.7)])
    ax.plot([9.75, 9.9, 9.9], [2.2, 2.2, 3.75], color=BLUE_E, lw=1.2)
    fig.tight_layout()
    fig.savefig(OUT + "fig_hill_flowchart.png", dpi=170, bbox_inches="tight")


def classification_tree():
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.set_xlim(0, 20); ax.set_ylim(0, 10); ax.axis("off")
    box(ax, 10, 9.2, 9.0, 0.8, "Evolutionary approaches to sports tournament scheduling", GREEN, round_=True, fs=10)
    box(ax, 5, 7.0, 7.4, 0.9, "Genetic Algorithm (GA)\nevolutionary search only, no local search", fs=9.5)
    box(ax, 15, 7.0, 7.4, 0.9, "Memetic Algorithm (MA)\nGA + local search on offspring", ORANGE, ORANGE_E, fs=9.5)
    leaves_ga = [(2.6, "Single-objective GA\n(trips / travel distance)\n[1], [3], [4]"),
                 (7.4, "Multi-objective GA\n(NSGA-II)\n[2], [5]")]
    leaves_ma = [(11.2, "Constraint-\npropagation\nrepair [6]"),
                 (13.7, "Simulated\nannealing\n(H/A flip, team\nswap) [7]"),
                 (16.2, "Tabu-guided\nsearch\n[8], [10]"),
                 (18.7, "Team-based\nhome-game\nrescheduling [9]")]
    for x, t in leaves_ga:
        box(ax, x, 3.6, 4.2, 1.6, t, fs=9)
        arrow(ax, [(5, 6.55), (5, 5.3), (x, 5.3), (x, 4.4)])
    for x, t in leaves_ma:
        box(ax, x, 3.4, 2.35, 2.0, t, fs=8.6)
        arrow(ax, [(15, 6.55), (15, 5.3), (x, 5.3), (x, 4.4)])
    arrow(ax, [(10, 8.8), (10, 8.2), (5, 8.2), (5, 7.45)])
    arrow(ax, [(10, 8.2), (15, 8.2), (15, 7.45)])
    fig.tight_layout()
    fig.savefig(OUT + "fig_classification_tree.png", dpi=170, bbox_inches="tight")


hill_flowchart()
classification_tree()
print("ok")
