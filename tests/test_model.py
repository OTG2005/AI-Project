"""Tests for scheduler/model.py (milestone M1): base rounds, decoding and the validity checker.

Run from the repository root:   python tests/test_model.py          (full: 10,000 chromosomes per n)
                                python tests/test_model.py --quick  (500 per n)
No packages needed. Every line prints PASS or FAIL, as in the labs.
"""
import copy
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scheduler.model import (Chromosome, base_rounds, chromosome_errors, copy_chromosome,  # noqa: E402
                             decode, format_schedule, is_valid, random_chromosome,
                             schedule_errors)

FAILURES = []
TEAM_COUNTS = range(4, 21, 2)          # the Phase 2 sizes, n = 4 .. 20


def check(what, got, expected):
    """A tiny test, as in the labs: PASS if got == expected, otherwise FAIL with both values."""
    if got == expected:
        print("PASS ", what)
    else:
        print("FAIL ", what, "-> got", got, "but expected", expected)
        FAILURES.append(what)


def mirror(first_half):
    """Full schedule from its first half: each row followed by the same row with signs reversed."""
    return [row + [-e for e in row] for row in first_half]


# Phase 1, Fig. 4.2: the 6-team chromosome and the schedule it decodes into (rounds 1-5).
FIG42 = Chromosome(pi=[2, 5, 1, 3, 0, 4],              # T1..T6 -> positions 3, 6, 2, 4, 1, 5 (1-based)
                   rho=[0, 2, 4, 3, 1],                # R1..R5 play base rounds 1, 3, 5, 4, 2 (1-based)
                   H=[[0, 0, 1], [1, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
FIG42_BEFORE = mirror([[4, 2, -3, 6, -5],              # T1: v T4, v T2, @ T3, v T6, @ T5
                       [5, -1, -6, -4, 3],             # T2
                       [-6, -4, 1, 5, -2],             # T3
                       [-1, 3, -5, 2, -6],             # T4
                       [-2, 6, 4, -3, 1],              # T5
                       [3, -5, 2, -1, 4]])             # T6
FIG42_AFTER = copy.deepcopy(FIG42_BEFORE)              # H/A flip of T4-T6: T4 now hosts T6 in R5
FIG42_AFTER[3][4], FIG42_AFTER[5][4] = 6, -4
FIG42_AFTER[3][9], FIG42_AFTER[5][9] = -6, 4


# ----------------------------------------------------------------------------------------
def test_base_rounds_by_hand():
    check("n = 4: base rounds worked out on paper", base_rounds(4),
          [[(0, 3), (1, 2)], [(0, 2), (1, 3)], [(0, 1), (2, 3)]])
    # Fig. 4.2 lists them 1-based: B1: 1-6,2-5,3-4 | B2: 1-3,2-6,4-5 | B3: 1-5,2-4,3-6 | B4: 1-2,3-5,4-6 | B5: 1-4,2-3,5-6
    fig = [[(1, 6), (2, 5), (3, 4)], [(1, 3), (2, 6), (4, 5)], [(1, 5), (2, 4), (3, 6)],
           [(1, 2), (3, 5), (4, 6)], [(1, 4), (2, 3), (5, 6)]]
    check("n = 6: the base rounds of Fig. 4.2", base_rounds(6),
          [[(p - 1, q - 1) for p, q in rnd] for rnd in fig])
    check("n = 2: one round with one game", base_rounds(2), [[(0, 1)]])


def test_base_rounds_properties():
    ok = True
    for n in range(2, 41, 2):
        B = base_rounds(n)
        pairs = [pair for rnd in B for pair in rnd]
        ok = ok and len(B) == n - 1
        ok = ok and all(sorted(x for pair in rnd for x in pair) == list(range(n)) for rnd in B)
        ok = ok and all(p < q for p, q in pairs) and all(rnd == sorted(rnd) for rnd in B)
        ok = ok and sorted(pairs) == [(p, q) for p in range(n) for q in range(p + 1, n)]
    check("n = 2..40: n-1 perfect matchings, each pair of positions exactly once", ok, True)


def test_bad_team_counts():
    for bad in (0, 1, 3, 7, -4, 4.0, "6", True):
        try:
            base_rounds(bad)
            check(f"base_rounds({bad!r}) is refused", "no error", "ValueError")
        except ValueError:
            check(f"base_rounds({bad!r}) is refused", "ValueError", "ValueError")


def test_decode_by_hand():
    # n = 4, identity pi and rho, lower position always hosts.
    S = decode(Chromosome([0, 1, 2, 3], [0, 1, 2], [[1, 1], [1, 1], [1, 1]]))
    check("n = 4: decoded schedule worked out on paper", S,
          mirror([[4, 3, 2], [3, 4, -1], [-2, -1, 4], [-1, -2, -3]]))
    check("Fig. 4.2: the chromosome decodes into the figure's schedule", decode(FIG42), FIG42_BEFORE)
    flipped = copy_chromosome(FIG42)
    flipped.H[1][2] = 1 - flipped.H[1][2]               # third bit of base round 2, as in the figure
    check("Fig. 4.2: after the H/A flip, T4 hosts T6 in R5 (and travels in R10)", decode(flipped), FIG42_AFTER)
    check("the flip did not change the parent chromosome", FIG42.H[1], [1, 0, 0])
    check("Fig. 4.2 schedule is valid (before and after the flip)",
          (is_valid(FIG42_BEFORE), is_valid(FIG42_AFTER)), (True, True))


def test_decode_uses_given_base_rounds():
    B = base_rounds(6)
    check("decode(c, B) equals decode(c)", decode(FIG42, B), decode(FIG42))


def test_format_schedule():
    text = format_schedule(FIG42_BEFORE, rounds=range(5)).splitlines()
    check("printed table: header", text[0].split(), ["Team", "R1", "R2", "R3", "R4", "R5"])
    check("printed table: row of T4 matches Fig. 4.2", text[4].split(),
          ["T4", "@", "T1", "v", "T3", "@", "T5", "v", "T2", "@", "T6"])


# ----------------------------------------------------------------------------------------
def test_validator_rejects_broken_schedules():
    def broken(change, mirrored=True):
        S = copy.deepcopy(FIG42_BEFORE)
        change(S)
        return schedule_errors(S, mirrored=mirrored)

    def set_entries(*cells):
        def change(S):
            for t, r, e in cells:
                S[t - 1][r - 1] = e
        return change

    cases = {
        "a team plays twice in one round (T1 and T2 both host T5 in R1)": set_entries((1, 1, 5)),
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

    # Venue of T1-T4 reversed in R1 only, both teams consistently: T4 hosts T1 twice, T1 never hosts T4.
    errors = broken(set_entries((1, 1, -4), (4, 1, 1)), mirrored=False)
    check("rejected without the mirror rule: an ordered fixture played twice and one missing",
          sorted(errors), ["T1 hosts T4 0 times, expected exactly once",
                           "T4 hosts T1 2 times, expected exactly once"])
    swapped = copy.deepcopy(FIG42_BEFORE)
    for row in swapped:
        row[5], row[6] = row[6], row[5]
    check("swapping two second-half rounds breaks only the mirror rule",
          (is_valid(swapped, mirrored=False), is_valid(swapped)), (True, False))
    check("an odd number of teams is refused", schedule_errors([[2], [-1], [0]]) != [], True)
    check("max_errors limits the number of messages",
          len(schedule_errors([[0] * 10 for _ in range(6)], max_errors=3)), 3)


def test_chromosome_checks():
    check("Fig. 4.2 chromosome is well formed", chromosome_errors(FIG42, 6), [])
    check("pi with a repeated position is refused",
          chromosome_errors(Chromosome([0, 0, 1, 3, 4, 5], FIG42.rho, FIG42.H), 6) != [], True)
    check("rho of the wrong length is refused",
          chromosome_errors(Chromosome(FIG42.pi, [0, 1, 2, 3], FIG42.H), 6) != [], True)
    check("H with a bit that is not 0 or 1 is refused",
          chromosome_errors(Chromosome(FIG42.pi, FIG42.rho, [[0, 2, 1]] + FIG42.H[1:]), 6) != [], True)


def test_random_chromosomes_are_repeatable():
    a = random_chromosome(10, random.Random(42))
    b = random_chromosome(10, random.Random(42))
    c = random_chromosome(10, random.Random(43))
    check("same seed gives the same chromosome", a, b)
    check("a different seed gives a different chromosome", a != c, True)


def fuzz(per_n):
    """Decode per_n random chromosomes for every n in TEAM_COUNTS; every schedule must be valid."""
    rng = random.Random(2026)
    start = time.perf_counter()
    for n in TEAM_COUNTS:
        B = base_rounds(n)
        bad_chromosomes = bad_schedules = 0
        for _ in range(per_n):
            c = random_chromosome(n, rng)
            bad_chromosomes += bool(chromosome_errors(c, n))
            bad_schedules += not is_valid(decode(c, B))
        check(f"n = {n:2}: {per_n} random chromosomes, all well formed and all decode to valid schedules",
              (bad_chromosomes, bad_schedules), (0, 0))
    print(f"      fuzzing took {time.perf_counter() - start:.1f} s")


# ----------------------------------------------------------------------------------------
def main():
    quick = "--quick" in sys.argv
    tests = [test_base_rounds_by_hand, test_base_rounds_properties, test_bad_team_counts,
             test_decode_by_hand, test_decode_uses_given_base_rounds, test_format_schedule,
             test_validator_rejects_broken_schedules, test_chromosome_checks,
             test_random_chromosomes_are_repeatable]
    for test in tests:
        print(f"\n-- {test.__name__}")
        test()
    print("\n-- fuzz")
    fuzz(500 if quick else 10_000)
    print(f"\n{'ALL PASSED' if not FAILURES else f'{len(FAILURES)} FAILED'}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
