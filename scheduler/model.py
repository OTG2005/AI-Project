"""Schedule model of Phase 1, Section 4.1 and Algorithm 4.1 (milestone M1).

Vocabulary
----------
* n          number of teams (even). Teams are labelled 1..n, as in the Phase 1 figures (T1..Tn).
* positions  0..n-1, the corners of the circle (polygon) method.
* base round one of the n-1 perfect matchings of the positions made by BASEROUNDS.
              B[k] is a list of n/2 pairs (p, q) with p < q, sorted by p.
* chromosome a triple (pi, rho, H):
    pi[t - 1] = position of team t                      (a permutation of 0..n-1)
    rho[r]    = base round played in round r, r < n-1   (a permutation of 0..n-2)
    H[k][m]   = 1 if, in pair m of base round k, the team in the LOWER position hosts
* schedule   S, a table with one row per team and one column per round (2(n-1) rounds):
    S[t - 1][r] = +j  means team t plays at HOME against team j in round r
    S[t - 1][r] = -j  means team t plays AWAY at team j in round r
  Rounds are numbered from 0 in the code and from 1 in printed output.

Every chromosome decodes into a valid mirrored double round-robin, so the GA and MA never
need a repair step. `schedule_errors` checks that claim independently of the decoder.
"""
import random
from collections import namedtuple

Chromosome = namedtuple("Chromosome", ["pi", "rho", "H"])


# ----------------------------------------------------------------------------------------
# Algorithm 4.1, lines 1-5: BASEROUNDS
# ----------------------------------------------------------------------------------------
def check_team_count(n):
    """Raise ValueError unless n is an even whole number of at least 2."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 2 or n % 2 != 0:
        raise ValueError(f"the number of teams must be an even integer >= 2, got {n!r}")


def base_rounds(n):
    """The circle (polygon) method: n-1 base rounds, each a perfect matching of positions 0..n-1.

    Base round k pairs position n-1 with k, and (k + a) with (k - a) for a = 1 .. n/2 - 1,
    all modulo n-1. Every pair of positions meets in exactly one base round.
    """
    check_team_count(n)
    B = []
    for k in range(n - 1):                                         # line 1
        pairs = [(k, n - 1)]                                       # line 2
        for a in range(1, n // 2):                                 # line 3
            p, q = (k + a) % (n - 1), (k - a) % (n - 1)
            pairs.append((min(p, q), max(p, q)))
        pairs.sort()                                               # line 4: by lower position
        B.append(pairs)
    return B                                                       # line 5


# ----------------------------------------------------------------------------------------
# Chromosomes
# ----------------------------------------------------------------------------------------
def random_chromosome(n, rng):
    """A random chromosome: random pi, random rho and random H. rng is a random.Random."""
    check_team_count(n)
    pi = list(range(n))
    rng.shuffle(pi)
    rho = list(range(n - 1))
    rng.shuffle(rho)
    H = [[rng.randint(0, 1) for _ in range(n // 2)] for _ in range(n - 1)]
    return Chromosome(pi, rho, H)


def chromosome_errors(chromosome, n):
    """Problems with the shape of a chromosome (empty list = well formed)."""
    check_team_count(n)
    pi, rho, H = chromosome
    errors = []
    if sorted(pi) != list(range(n)):
        errors.append(f"pi must be a permutation of 0..{n - 1}, got {pi}")
    if sorted(rho) != list(range(n - 1)):
        errors.append(f"rho must be a permutation of 0..{n - 2}, got {rho}")
    if len(H) != n - 1 or any(len(row) != n // 2 for row in H):
        errors.append(f"H must have {n - 1} rows of {n // 2} bits")
    elif any(bit not in (0, 1) for row in H for bit in row):
        errors.append("every entry of H must be 0 or 1")
    return errors


def copy_chromosome(chromosome):
    """A deep copy, so that operators can change it without touching the parent."""
    pi, rho, H = chromosome
    return Chromosome(pi[:], rho[:], [row[:] for row in H])


# ----------------------------------------------------------------------------------------
# Algorithm 4.1, lines 6-13: DECODE
# ----------------------------------------------------------------------------------------
def decode(chromosome, B=None):
    """Turn a chromosome into its schedule table S (mirrored double round-robin).

    B can be passed in to avoid rebuilding the base rounds for every decode.
    """
    pi, rho, H = chromosome
    n = len(pi)
    if B is None:
        B = base_rounds(n)
    half = n - 1
    team_at = [0] * n                                   # inverse of pi: position -> team label
    for t in range(1, n + 1):
        team_at[pi[t - 1]] = t
    S = [[0] * (2 * half) for _ in range(n)]
    for r in range(half):                                          # line 6
        k = rho[r]                                                 # line 7
        for m, (p, q) in enumerate(B[k]):                          # line 8
            a, b = team_at[p], team_at[q]                          # line 9
            if H[k][m] == 1:                                       # line 10
                host, guest = a, b
            else:
                host, guest = b, a
            S[host - 1][r] = +guest                                # line 11
            S[guest - 1][r] = -host
            S[host - 1][r + half] = -guest                         # line 12: mirrored half
            S[guest - 1][r + half] = +host
    return S                                                       # line 13


# ----------------------------------------------------------------------------------------
# Validity checker (independent of decode)
# ----------------------------------------------------------------------------------------
def schedule_errors(S, mirrored=True, max_errors=20):
    """Every rule that S breaks, as readable messages (empty list = valid schedule).

    Hard rules of Phase 1, Section 2.1:
      1. S has n rows (n even) and 2(n-1) rounds; every entry is +j or -j for another team j;
      2. each team plays exactly once per round, and both teams agree on the game
         (S[t][r] = +j exactly when S[j][r] = -t);
      3. every ordered fixture (i at home to j) is played exactly once.
    And, when mirrored is True,
      4. round r + n - 1 repeats round r with home and away reversed.
    """
    errors = []

    def add(message):
        errors.append(message)
        return len(errors) >= max_errors

    n = len(S)
    if n < 2 or n % 2 != 0:
        return [f"the schedule must have an even number (>= 2) of team rows, got {n}"]
    rounds = 2 * (n - 1)
    for t in range(1, n + 1):
        if len(S[t - 1]) != rounds:
            return [f"T{t} has {len(S[t - 1])} rounds, expected 2(n-1) = {rounds}"]

    # Rule 1: every entry names another team.
    entries_ok = True
    for t in range(1, n + 1):
        for r, e in enumerate(S[t - 1]):
            if not isinstance(e, int) or isinstance(e, bool) or not 1 <= abs(e) <= n:
                entries_ok = False
                if add(f"round {r + 1}: T{t} has entry {e!r}, expected +j or -j with 1 <= j <= {n}"):
                    return errors
            elif abs(e) == t:
                entries_ok = False
                if add(f"round {r + 1}: T{t} plays against itself"):
                    return errors
    if not entries_ok:
        return errors

    # Rule 2: both teams of every game agree, so each team is in exactly one game per round.
    for r in range(rounds):
        for t in range(1, n + 1):
            e = S[t - 1][r]
            j = abs(e)
            if S[j - 1][r] != (-t if e > 0 else t):
                where = "home against" if e > 0 else "away at"
                if add(f"round {r + 1}: T{t} is {where} T{j}, but T{j} has entry {S[j - 1][r]:+d}"):
                    return errors

    # Rule 3: every ordered fixture (i hosts j) exactly once.
    hosted = [[0] * (n + 1) for _ in range(n + 1)]
    for t in range(1, n + 1):
        for e in S[t - 1]:
            if e > 0:
                hosted[t][e] += 1
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            if i != j and hosted[i][j] != 1:
                if add(f"T{i} hosts T{j} {hosted[i][j]} times, expected exactly once"):
                    return errors

    # Rule 4: mirrored second half.
    if mirrored:
        half = n - 1
        for t in range(1, n + 1):
            for r in range(half):
                if S[t - 1][r + half] != -S[t - 1][r]:
                    if add(f"round {r + half + 1} of T{t} is {S[t - 1][r + half]:+d}, "
                           f"but the mirror of round {r + 1} is {-S[t - 1][r]:+d}"):
                        return errors
    return errors


def is_valid(S, mirrored=True):
    """True when S is a valid (mirrored) double round-robin schedule."""
    return not schedule_errors(S, mirrored=mirrored, max_errors=1)


# ----------------------------------------------------------------------------------------
# Display
# ----------------------------------------------------------------------------------------
def format_schedule(S, rounds=None):
    """The schedule as text, one row per team, in the notation of Phase 1 Fig. 4.2:
    'v T4' = home against T4, '@ T1' = away at T1. rounds selects the columns (0-based)."""
    n = len(S)
    if rounds is None:
        rounds = range(len(S[0]))
    rounds = list(rounds)
    width = len(f"@ T{n}")
    lines = ["Team".ljust(5) + " ".join(f"R{r + 1}".ljust(width) for r in rounds)]
    for t in range(1, n + 1):
        cells = [(f"v T{e}" if e > 0 else f"@ T{-e}").ljust(width) for e in (S[t - 1][r] for r in rounds)]
        lines.append(f"T{t}".ljust(5) + " ".join(cells))
    return "\n".join(lines)


if __name__ == "__main__":
    demo = random_chromosome(6, random.Random(0))
    schedule = decode(demo)
    print("chromosome:", demo)
    print(format_schedule(schedule))
    print("valid:", is_valid(schedule))
