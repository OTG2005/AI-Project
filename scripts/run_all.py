"""Run every test, and optionally every experiment and figure, with one command.

    python scripts/run_all.py                 tests only (a few minutes)
    python scripts/run_all.py --experiments   tests, then all experiments and figures (several hours)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ["tests/test_main_code.py", "tests/test_gui.py"]
EXPERIMENTS = [["experiments/run_experiments.py", stage] for stage in ("calib", "main", "memory", "nl", "avail")]


def run(args):
    print(f"\n=== python {' '.join(args)}", flush=True)
    return subprocess.run([sys.executable, *args], cwd=ROOT).returncode


def main():
    failed = [t for t in TESTS if run([t]) != 0]
    if failed:
        print("\nFailed:", ", ".join(failed))
        return 1
    if "--experiments" in sys.argv:
        for args in EXPERIMENTS + [["experiments/plot_results.py"]]:
            if run(args) != 0:
                return 1
    print("\nAll done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
