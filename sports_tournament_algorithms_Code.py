"""Sports Scheduler: the main code of the project (26CSCI05I, Group 36, Project Idea 11).

A mirrored double round-robin league of n teams (n even) is scheduled by a Genetic Algorithm
(GA) and by a Memetic Algorithm (MA = the same GA plus a local search on every child).

Chromosome (pi, rho, home_bits), decoded with the circle (polygon) method:
    pi[p]           team placed at position p of the circle (team indices 0..n-1)
    rho[r]          base round played in round r of the first half
    home_bits[k][m] 1 if, in pair m of base round k, the team at the LOWER position hosts
Note: Phase 1 wrote pi the other way round (pi[t] = position of team t); both describe the
same set of schedules. Every chromosome decodes to a valid schedule, so no repair is needed.

Fitness f = total travel distance + penalty_weight * (V + C), where V counts home or away streaks
longer than max_streak and C counts home games in rounds when the team's venue is unavailable.

Sections of this file:
    Chromosome, Evaluation, TournamentProblem   model, decoding and fitness
    GeneticAlgorithm                            GA (Lab 7)
    MemeticAlgorithm                            GA + local search (sa, tabu, hill, great_deluge, vns)
    schedule_errors / is_valid / format_schedule  schedule checker written separately from decode
    schedule_chart                              coloured schedule chart (matplotlib, only when used)
    load_problem / save_json / main             command-line interface

Run `python sports_tournament_algorithms_Code.py --help` for the options.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

@dataclass
class Chromosome:
    pi: list[int]
    rho: list[int]
    home_bits: list[list[int]]

    def clone(self) -> "Chromosome":
        return Chromosome(self.pi[:], self.rho[:], [row[:] for row in self.home_bits])

@dataclass
class Evaluation:
    fitness: float
    travel_distance: float
    streak_violations: int
    venue_conflicts: int = 0          # home games in a round when the team's venue is unavailable

    @property
    def feasible(self) -> bool:
        """True when the schedule breaks no soft rule (no long streak, no venue conflict)."""
        return self.streak_violations == 0 and self.venue_conflicts == 0

class TournamentProblem:

    def __init__(
        self,
        teams: list[str],
        distances: list[list[float]],
        max_streak: int = 3,
        penalty_weight: Optional[float] = None,
        unavailable: Optional[list[tuple[int, int]]] = None,
    ) -> None:
        """unavailable: (team index, round index) pairs, both from 0, in which that team's venue
        cannot host a game. Rounds run over the whole season, 0 .. 2(n-1)-1."""
        if len(teams) < 4 or len(teams) % 2:
            raise ValueError("The number of teams must be even and at least 4.")
        if len(set(teams)) != len(teams):
            raise ValueError("Team names must be unique.")
        n = len(teams)
        if len(distances) != n or any(len(row) != n for row in distances):
            raise ValueError("Distance matrix must be an n x n matrix.")
        matrix = [[float(value) for value in row] for row in distances]
        for i in range(n):
            for j in range(n):
                if matrix[i][j] < 0:
                    raise ValueError("Distances cannot be negative.")
                if i == j and matrix[i][j] != 0:
                    raise ValueError("Distance from a venue to itself must be zero.")
                if abs(matrix[i][j] - matrix[j][i]) > 1e-9:
                    raise ValueError("Distance matrix must be symmetric.")
        if max_streak < 1:
            raise ValueError("Maximum streak must be at least 1.")
        blocked = set()
        for pair in unavailable or []:
            team, round_index = (int(value) for value in pair)
            if not 0 <= team < n or not 0 <= round_index < 2 * (n - 1):
                raise ValueError(f"Unavailable venue {pair} is outside the teams or rounds.")
            blocked.add((team, round_index))
        self.unavailable = blocked

        self.teams = teams[:]
        self.distances = matrix
        self.n = n
        self.max_streak = max_streak
        max_distance = max(max(row) for row in matrix)
                                                                                
        safe_penalty = n * (2 * n - 1) * max_distance + 1.0
        self.penalty_weight = float(penalty_weight) if penalty_weight is not None else safe_penalty
        if self.penalty_weight <= 0:
            raise ValueError("Penalty weight must be positive.")
        self.base_rounds = self._build_base_rounds()

    def _build_base_rounds(self) -> list[list[tuple[int, int]]]:
        rounds = []
        for k in range(self.n - 1):
            pairs = [(k, self.n - 1)]
            for a in range(1, self.n // 2):
                x = (k + a) % (self.n - 1)
                y = (k - a) % (self.n - 1)
                pairs.append((min(x, y), max(x, y)))
            rounds.append(sorted(pairs))
        return rounds

    def decode(self, chromosome: Chromosome) -> list[list[tuple[int, int]]]:
        n = self.n
        if sorted(chromosome.pi) != list(range(n)):
            raise ValueError("pi must be a permutation of team indices.")
        if sorted(chromosome.rho) != list(range(n - 1)):
            raise ValueError("rho must be a permutation of base-round indices.")
        if len(chromosome.home_bits) != n - 1:
            raise ValueError("Incorrect number of home/away rows.")

        first_half = []
        for base_index in chromosome.rho:
            pairs = self.base_rounds[base_index]
            if len(chromosome.home_bits[base_index]) != len(pairs):
                raise ValueError("Incorrect number of home/away genes in a row.")
            matches = []
            for pair_index, (p, q) in enumerate(pairs):
                a, b = chromosome.pi[p], chromosome.pi[q]
                bit = chromosome.home_bits[base_index][pair_index]
                if bit not in (0, 1):
                    raise ValueError("Home/away genes must be 0 or 1.")
                matches.append((a, b) if bit else (b, a))
            first_half.append(matches)
        second_half = [[(away, home) for home, away in row] for row in first_half]
        return first_half + second_half

    def evaluate(self, chromosome: Chromosome) -> Evaluation:
        schedule = self.decode(chromosome)
        travel = 0.0
        violations = 0
        conflicts = 0

        for team in range(self.n):
            location = team
            previous_type = None
            streak = 0
            for round_index, round_matches in enumerate(schedule):
                match = next((pair for pair in round_matches if team in pair), None)
                if match is None:
                    raise RuntimeError("Invalid decoded round: team has no match.")
                home, away = match
                if team == home:
                    kind, venue = "H", team
                    if (team, round_index) in self.unavailable:
                        conflicts += 1
                else:
                    kind, venue = "A", home
                travel += self.distances[location][venue]
                location = venue
                streak = streak + 1 if kind == previous_type else 1
                previous_type = kind
                if streak > self.max_streak:
                    violations += 1
            travel += self.distances[location][team]

        return Evaluation(travel + self.penalty_weight * (violations + conflicts),
                          travel, violations, conflicts)

    def baseline(self) -> Chromosome:
        home_bits = [
            [1 if (round_index + pair_index) % 2 == 0 else 0
             for pair_index, _ in enumerate(pairs)]
            for round_index, pairs in enumerate(self.base_rounds)
        ]
        return Chromosome(list(range(self.n)), list(range(self.n - 1)), home_bits)

    def schedule_dict(self, chromosome: Chromosome) -> dict[str, list[dict[str, str]]]:
        return {
            f"Round {i}": [
                {"home": self.teams[h], "away": self.teams[a]}
                for h, a in matches
            ]
            for i, matches in enumerate(self.decode(chromosome), start=1)
        }

    def schedule_table(self, chromosome: Chromosome) -> list[list[int]]:
        """The schedule as a team-by-round table: S[t][r] = +(j+1) if team t is at home against
        team j in round r, and -(j+1) if team t plays away at team j (teams numbered from 1)."""
        return rounds_to_table(self.decode(chromosome), self.n)


def rounds_to_table(rounds: list[list[tuple[int, int]]], n: int) -> list[list[int]]:
    """Turn a list of rounds of (home, away) pairs into the team-by-round table S."""
    table = [[0] * len(rounds) for _ in range(n)]
    for r, matches in enumerate(rounds):
        for home, away in matches:
            table[home][r] = away + 1
            table[away][r] = -(home + 1)
    return table

class GeneticAlgorithm:

    def __init__(
        self, problem: TournamentProblem, population_size: int = 40,
        generations: int = 150, elite_count: int = 3,
        crossover_rate: float = 0.9, mutation_rate: float = 0.25,
        stall_limit: int = 45, seed: int = 42,
        max_evaluations: Optional[int] = None,
    ) -> None:
        if population_size < 4:
            raise ValueError("Population size must be at least 4.")
        if generations < 1:
            raise ValueError("Generations must be at least 1.")
        if not 1 <= elite_count < population_size:
            raise ValueError("Elite count must be in [1, population_size-1].")
        if not 0 <= crossover_rate <= 1 or not 0 <= mutation_rate <= 1:
            raise ValueError("Crossover and mutation rates must be between 0 and 1.")
        if max_evaluations is not None and max_evaluations < population_size:
            raise ValueError("The evaluation budget must be at least the population size.")
        self.problem = problem
        self.population_size = population_size
        self.generations = generations
        self.elite_count = elite_count
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.stall_limit = stall_limit
        self.max_evaluations = max_evaluations
        self.rng = random.Random(seed)
        self.evaluations = 0
        self.history: list[dict[str, float]] = []

    def random_chromosome(self) -> Chromosome:
        pi = list(range(self.problem.n))
        rho = list(range(self.problem.n - 1))
        self.rng.shuffle(pi)
        self.rng.shuffle(rho)
        bits = [
            [self.rng.randint(0, 1) for _ in pairs]
            for pairs in self.problem.base_rounds
        ]
        return Chromosome(pi, rho, bits)

    def evaluate(self, chromosome: Chromosome) -> Evaluation:
        self.evaluations += 1
        return self.problem.evaluate(chromosome)

    def tournament_selection(self, population: list[Chromosome],
                             scores: list[Evaluation]) -> Chromosome:
        i, j = self.rng.sample(range(len(population)), 2)
        return population[i] if scores[i].fitness <= scores[j].fitness else population[j]

    def order_crossover(self, first: list[int], second: list[int]) -> list[int]:
        left, right = sorted(self.rng.sample(range(len(first)), 2))
        child: list[Optional[int]] = [None] * len(first)
        child[left:right + 1] = first[left:right + 1]
        used = set(first[left:right + 1])
        remaining = [gene for gene in second if gene not in used]
        positions = list(range(right + 1, len(first))) + list(range(left))
        for position, gene in zip(positions, remaining):
            child[position] = gene
        return [int(gene) for gene in child]

    def crossover(self, a: Chromosome, b: Chromosome) -> Chromosome:
        pi = self.order_crossover(a.pi, b.pi)
        rho = self.order_crossover(a.rho, b.rho)
        bits = [
            (a.home_bits[k] if self.rng.random() < 0.5 else b.home_bits[k])[:]
            for k in range(self.problem.n - 1)
        ]
        return Chromosome(pi, rho, bits)

    def mutate(self, chromosome: Chromosome) -> None:
        move = self.rng.choice(("ha_flip", "team_swap", "round_swap"))
        if move == "ha_flip":
            r = self.rng.randrange(self.problem.n - 1)
            p = self.rng.randrange(len(self.problem.base_rounds[r]))
            chromosome.home_bits[r][p] ^= 1
        elif move == "team_swap":
            i, j = self.rng.sample(range(self.problem.n), 2)
            chromosome.pi[i], chromosome.pi[j] = chromosome.pi[j], chromosome.pi[i]
        else:
            i, j = self.rng.sample(range(self.problem.n - 1), 2)
            chromosome.rho[i], chromosome.rho[j] = chromosome.rho[j], chromosome.rho[i]

    def neighbour(self, chromosome: Chromosome, move_type: Optional[str] = None) -> Chromosome:
        candidate = chromosome.clone()
        move = move_type or self.rng.choice(("ha_flip", "team_swap", "round_swap"))
        if move == "ha_flip":
            r = self.rng.randrange(self.problem.n - 1)
            p = self.rng.randrange(len(self.problem.base_rounds[r]))
            candidate.home_bits[r][p] ^= 1
        elif move == "team_swap":
            i, j = self.rng.sample(range(self.problem.n), 2)
            candidate.pi[i], candidate.pi[j] = candidate.pi[j], candidate.pi[i]
        elif move == "round_swap":
            i, j = self.rng.sample(range(self.problem.n - 1), 2)
            candidate.rho[i], candidate.rho[j] = candidate.rho[j], candidate.rho[i]
        else:
            raise ValueError(f"Unknown neighbourhood move: {move}")
        return candidate

    def run(self) -> dict[str, Any]:
        started = time.perf_counter()
        population = [self.random_chromosome() for _ in range(self.population_size)]
        scores = [self.evaluate(ind) for ind in population]
        best_i = min(range(len(scores)), key=lambda i: scores[i].fitness)
        best, best_score = population[best_i].clone(), scores[best_i]
        stall = 0

        for generation in range(1, self.generations + 1):
            ranked = sorted(range(len(scores)), key=lambda i: scores[i].fitness)
            next_pop = [population[i].clone() for i in ranked[:self.elite_count]]
            while len(next_pop) < self.population_size:
                p1 = self.tournament_selection(population, scores)
                p2 = self.tournament_selection(population, scores)
                child = self.crossover(p1, p2) if self.rng.random() < self.crossover_rate else p1.clone()
                if self.rng.random() < self.mutation_rate:
                    self.mutate(child)
                next_pop.append(child)

            population = next_pop
            scores = [self.evaluate(ind) for ind in population]
            gen_i = min(range(len(scores)), key=lambda i: scores[i].fitness)
            if scores[gen_i].fitness < best_score.fitness:
                best, best_score, stall = population[gen_i].clone(), scores[gen_i], 0
            else:
                stall += 1
            self.history.append({
                "generation": generation, "best_fitness": best_score.fitness,
                "travel": best_score.travel_distance,
                "streak_violations": best_score.streak_violations,
            })
            if stall >= self.stall_limit or self._budget_spent():
                break

        return self._result(best, best_score, started)

    def _budget_spent(self) -> bool:
        return self.max_evaluations is not None and self.evaluations >= self.max_evaluations

    def _result(self, best: Chromosome, score: Evaluation, started: float) -> dict[str, Any]:
        return {
            "best_chromosome": best, "evaluation": score,
            "generations_completed": len(self.history),
            "fitness_evaluations": self.evaluations,
            "execution_seconds": time.perf_counter() - started,
            "history": self.history[:],
        }

class MemeticAlgorithm(GeneticAlgorithm):

    METHODS = ("sa", "tabu", "hill", "great_deluge", "vns")

    def __init__(self, *args: Any, local_search: str = "sa",
                 local_search_steps: int = 12, hill_samples: int = 5,
                 hill_sideways: int = 2, hill_first_improvement: bool = True,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if local_search not in self.METHODS:
            raise ValueError(f"Local search must be one of: {', '.join(self.METHODS)}")
        if local_search_steps < 1:
            raise ValueError("Local-search steps must be at least 1.")
        if hill_samples < 1:
            raise ValueError("Hill-climbing samples must be at least 1.")
        if hill_sideways < 0:
            raise ValueError("Hill-climbing sideways moves cannot be negative.")
        self.local_search = local_search
        self.local_search_steps = local_search_steps
        self.hill_samples = hill_samples
        self.hill_sideways = hill_sideways
        self.hill_first_improvement = hill_first_improvement
        self.hill_moves = self._useful_moves()

    def _useful_moves(self) -> tuple[str, ...]:
        n = self.problem.n
        off_diagonal = {self.problem.distances[i][j]
                        for i in range(n) for j in range(n) if i != j}
        if len(off_diagonal) == 1:
            return ("ha_flip", "round_swap")
        return ("ha_flip", "team_swap", "round_swap")

    def local_improve(self, start: Chromosome, start_score: Evaluation) -> tuple[Chromosome, Evaluation]:
        methods = {
            "sa": self._simulated_annealing,
            "tabu": self._tabu_search,
            "hill": self._hill_climbing,
            "great_deluge": self._great_deluge,
            "vns": self._variable_neighbourhood_search,
        }
        return methods[self.local_search](start, start_score)

    def _simulated_annealing(self, start: Chromosome, score: Evaluation) -> tuple[Chromosome, Evaluation]:
        current, current_score = start.clone(), score
        best, best_score = current.clone(), current_score
        temperature = 2.0
        cooling_rate = 0.8
        moves_per_temperature = 5
        minimum_temperature = 0.3

        while temperature > minimum_temperature:
            for _ in range(moves_per_temperature):
                move = "ha_flip" if self.rng.random() < 0.5 else "team_swap"
                candidate = self.neighbour(current, move)
                candidate_score = self.evaluate(candidate)

                fitness_change = candidate_score.fitness - current_score.fitness
                accept_move = fitness_change <= 0
                if not accept_move:
                    acceptance_chance = math.exp(-fitness_change / temperature)
                    accept_move = self.rng.random() < acceptance_chance
                if not accept_move:
                    continue

                current, current_score = candidate, candidate_score
                if current_score.fitness < best_score.fitness:
                    best, best_score = current.clone(), current_score

            temperature *= cooling_rate

        return best, best_score

    def _tabu_search(self, start: Chromosome,
                     score: Evaluation) -> tuple[Chromosome, Evaluation]:
        current, current_score = start.clone(), score
        best, best_score = current.clone(), current_score
        tabu_queue: list[tuple[Any, ...]] = []
        tenure = max(3, self.local_search_steps // 3)
        for _ in range(self.local_search_steps):
            candidates = []
            for _ in range(5):
                candidate = self.neighbour(current)
                candidate_score = self.evaluate(candidate)
                signature = self._signature(candidate)
                is_tabu = signature in tabu_queue
                                                                                  
                if not is_tabu or candidate_score.fitness < best_score.fitness:
                    candidates.append((candidate_score.fitness, candidate, candidate_score, signature))
            if not candidates:
                continue
            _, current, current_score, signature = min(candidates, key=lambda item: item[0])
            tabu_queue.append(signature)
            if len(tabu_queue) > tenure:
                tabu_queue.pop(0)
            if current_score.fitness < best_score.fitness:
                best, best_score = current.clone(), current_score
        return best, best_score

    def _hill_climbing(self, start: Chromosome,
                       score: Evaluation) -> tuple[Chromosome, Evaluation]:
        current, current_score = start.clone(), score
        sideways_left = self.hill_sideways
        for _ in range(self.local_search_steps):
            best_candidate, best_candidate_score = None, None
            for _ in range(self.hill_samples):
                candidate = self.neighbour(current, self.rng.choice(self.hill_moves))
                candidate_score = self.evaluate(candidate)
                if (best_candidate_score is None
                        or candidate_score.fitness < best_candidate_score.fitness):
                    best_candidate, best_candidate_score = candidate, candidate_score
                if (self.hill_first_improvement
                        and best_candidate_score.fitness < current_score.fitness):
                    break
            if best_candidate_score.fitness < current_score.fitness:
                current, current_score = best_candidate, best_candidate_score
            elif best_candidate_score.fitness == current_score.fitness and sideways_left > 0:
                current, current_score = best_candidate, best_candidate_score
                sideways_left -= 1
            else:
                break
        return current, current_score

    def _great_deluge(self, start: Chromosome,
                      score: Evaluation) -> tuple[Chromosome, Evaluation]:
        current, current_score = start.clone(), score
        best, best_score = current.clone(), current_score
        water_level = current_score.fitness * 1.10 + 1.0
        decrement = max(0.01, (water_level - max(0.0, current_score.fitness * 0.90))
                        / self.local_search_steps)
        for _ in range(self.local_search_steps):
            candidate = self.neighbour(current)
            candidate_score = self.evaluate(candidate)
            if candidate_score.fitness <= water_level:
                current, current_score = candidate, candidate_score
            if current_score.fitness < best_score.fitness:
                best, best_score = current.clone(), current_score
            water_level -= decrement
        return best, best_score

    def _variable_neighbourhood_search(self, start: Chromosome,
                                       score: Evaluation) -> tuple[Chromosome, Evaluation]:
        current, current_score = start.clone(), score
        best, best_score = current.clone(), current_score
        neighbourhoods = ("ha_flip", "team_swap", "round_swap")
        k = 0
        attempts = 0
        while attempts < self.local_search_steps:
            candidate = self.neighbour(current, neighbourhoods[k])
            candidate_score = self.evaluate(candidate)
            attempts += 1
            if candidate_score.fitness < current_score.fitness:
                current, current_score = candidate, candidate_score
                k = 0                                                     
                if current_score.fitness < best_score.fitness:
                    best, best_score = current.clone(), current_score
            else:
                k = (k + 1) % len(neighbourhoods)
        return best, best_score

    @staticmethod
    def _signature(chromosome: Chromosome) -> tuple[Any, ...]:
        return (tuple(chromosome.pi), tuple(chromosome.rho),
                tuple(tuple(row) for row in chromosome.home_bits))

    def run(self) -> dict[str, Any]:
        started = time.perf_counter()
        population = [self.random_chromosome() for _ in range(self.population_size)]
        scores = [self.evaluate(ind) for ind in population]
        best_i = min(range(len(scores)), key=lambda i: scores[i].fitness)
        best, best_score = population[best_i].clone(), scores[best_i]
        stall = 0

        for generation in range(1, self.generations + 1):
            ranked = sorted(range(len(scores)), key=lambda i: scores[i].fitness)
            next_pop = [population[i].clone() for i in ranked[:self.elite_count]]
            next_scores = [scores[i] for i in ranked[:self.elite_count]]

            while len(next_pop) < self.population_size:
                p1 = self.tournament_selection(population, scores)
                p2 = self.tournament_selection(population, scores)
                child = self.crossover(p1, p2) if self.rng.random() < self.crossover_rate else p1.clone()
                if self.rng.random() < self.mutation_rate:
                    self.mutate(child)
                child_score = self.evaluate(child)
                child, child_score = self.local_improve(child, child_score)
                next_pop.append(child)
                next_scores.append(child_score)

            population, scores = next_pop, next_scores
            gen_i = min(range(len(scores)), key=lambda i: scores[i].fitness)
            if scores[gen_i].fitness < best_score.fitness:
                best, best_score, stall = population[gen_i].clone(), scores[gen_i], 0
            else:
                stall += 1
            self.history.append({
                "generation": generation, "best_fitness": best_score.fitness,
                "travel": best_score.travel_distance,
                "streak_violations": best_score.streak_violations,
            })
            if stall >= self.stall_limit or self._budget_spent():
                break
        return self._result(best, best_score, started)


# ---------------------------------------------------------------------------------------
# Schedule checker. It does not use decode, so it can show that decode is correct.
# ---------------------------------------------------------------------------------------
def schedule_errors(S: list[list[int]], mirrored: bool = True, max_errors: int = 20) -> list[str]:
    """Every hard rule that the table S breaks, as readable messages (empty list = valid).

    S[t-1][r] = +j means team t is at home against team j in round r; -j means away at team j.
      1. n rows (n even), 2(n-1) rounds, every entry +j or -j for another team j;
      2. both teams of a game agree (S[t][r] = +j exactly when S[j][r] = -t), so every team
         plays exactly once per round;
      3. every ordered fixture (i at home to j) is played exactly once;
      4. if mirrored, round r + n - 1 repeats round r with home and away reversed.
    """
    errors: list[str] = []

    def add(message: str) -> bool:
        errors.append(message)
        return len(errors) >= max_errors

    n = len(S)
    if n < 2 or n % 2 != 0:
        return [f"the schedule must have an even number (>= 2) of team rows, got {n}"]
    rounds = 2 * (n - 1)
    for t in range(1, n + 1):
        if len(S[t - 1]) != rounds:
            return [f"T{t} has {len(S[t - 1])} rounds, expected 2(n-1) = {rounds}"]

    entries_ok = True                                        # rule 1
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

    for r in range(rounds):                                  # rule 2
        for t in range(1, n + 1):
            e = S[t - 1][r]
            j = abs(e)
            if S[j - 1][r] != (-t if e > 0 else t):
                where = "home against" if e > 0 else "away at"
                if add(f"round {r + 1}: T{t} is {where} T{j}, but T{j} has entry {S[j - 1][r]:+d}"):
                    return errors

    hosted = [[0] * (n + 1) for _ in range(n + 1)]           # rule 3
    for t in range(1, n + 1):
        for e in S[t - 1]:
            if e > 0:
                hosted[t][e] += 1
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            if i != j and hosted[i][j] != 1:
                if add(f"T{i} hosts T{j} {hosted[i][j]} times, expected exactly once"):
                    return errors

    if mirrored:                                             # rule 4
        half = n - 1
        for t in range(1, n + 1):
            for r in range(half):
                if S[t - 1][r + half] != -S[t - 1][r]:
                    if add(f"round {r + half + 1} of T{t} is {S[t - 1][r + half]:+d}, "
                           f"but the mirror of round {r + 1} is {-S[t - 1][r]:+d}"):
                        return errors
    return errors


def is_valid(S: list[list[int]], mirrored: bool = True) -> bool:
    """True when S is a valid (mirrored) double round-robin schedule."""
    return not schedule_errors(S, mirrored=mirrored, max_errors=1)


def format_schedule(S: list[list[int]], names: Optional[list[str]] = None) -> str:
    """The table as text, one row per team: 'v T4' = at home against T4, '@ T1' = away at T1."""
    n = len(S)
    names = names or [f"T{t}" for t in range(1, n + 1)]
    width = max(len(name) for name in names) + 2             # "v " or "@ " plus the name
    first = max(len("Team"), width - 2) + 1
    lines = ["Team".ljust(first) + " ".join(f"R{r + 1}".ljust(width) for r in range(len(S[0])))]
    for t in range(n):
        cells = [(f"v {names[e - 1]}" if e > 0 else f"@ {names[-e - 1]}").ljust(width) for e in S[t]]
        lines.append(names[t].ljust(first) + " ".join(cells))
    return "\n".join(lines)


CHART_PALETTE = {"home": "#4e79a7", "away": "#f28e2b", "text_home": "white", "text_away": "white",
                 "gap": "white", "conflict": "#d62728", "blocked": "#555555", "streak": "black",
                 "mirror": "black"}


def schedule_chart(problem: TournamentProblem, chromosome: Chromosome, title: str = "",
                   palette: Optional[dict[str, str]] = None):
    """A coloured team-by-round chart of a schedule (a matplotlib Figure).

    Home games are blue and away games orange; each cell names the opponent. A red border marks
    a home game in a round when the team's venue is unavailable (a venue conflict), a hatched
    cell a blocked round in which the team is away (no conflict), and a black dot a game that
    extends a home or away run beyond max_streak. Needs matplotlib (used in Lab 7).
    `palette` can override any colour in CHART_PALETTE (the GUI uses a softer set).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, Rectangle

    c = dict(CHART_PALETTE, **(palette or {}))
    table = problem.schedule_table(chromosome)
    n, rounds = problem.n, len(table[0])
    home_colour, away_colour = c["home"], c["away"]
    fig, ax = plt.subplots(figsize=(max(7.0, 0.62 * rounds + 1.6), max(2.6, 0.42 * n + 1.3)))
    for t in range(n):
        run_kind, run_length = None, 0
        for r in range(rounds):
            entry = table[t][r]
            home = entry > 0
            run_length = run_length + 1 if home == run_kind else 1
            run_kind = home
            y = n - 1 - t
            ax.add_patch(Rectangle((r, y), 1, 1, facecolor=home_colour if home else away_colour,
                                   edgecolor=c["gap"], linewidth=1.2))
            blocked = (t, r) in problem.unavailable
            if blocked and home:
                ax.add_patch(Rectangle((r + 0.05, y + 0.05), 0.9, 0.9, fill=False,
                                       edgecolor=c["conflict"], linewidth=2.4))
            elif blocked:
                ax.add_patch(Rectangle((r, y), 1, 1, fill=False, hatch="///",
                                       edgecolor=c["blocked"], linewidth=0))
            if run_length > problem.max_streak:
                ax.plot(r + 0.85, y + 0.8, "o", color=c["streak"], markersize=3.5)
            opponent = problem.teams[abs(entry) - 1]
            ax.text(r + 0.5, y + 0.5, opponent if len(opponent) <= 5 else opponent[:4] + ".",
                    ha="center", va="center", fontsize=7.5,
                    color=c["text_home"] if home else c["text_away"])
    ax.axvline(rounds / 2, color=c["mirror"], linewidth=1.5, linestyle="--")
    ax.set_xlim(0, rounds)
    ax.set_ylim(0, n)
    ax.set_xticks([r + 0.5 for r in range(rounds)], [f"R{r + 1}" for r in range(rounds)], fontsize=8)
    ax.set_yticks([n - 1 - t + 0.5 for t in range(n)], problem.teams, fontsize=8)
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    legend = [Patch(facecolor=home_colour, label="home (cell = opponent)"),
              Patch(facecolor=away_colour, label="away (cell = host)")]
    if problem.unavailable:
        legend += [Patch(facecolor="white", edgecolor=c["conflict"], linewidth=2, label="venue conflict"),
                   Patch(facecolor="white", edgecolor=c["blocked"], hatch="///", label="venue unavailable, team away")]
    ax.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.5, -0.07 if n > 6 else -0.12),
              ncol=len(legend), fontsize=8, frameon=False)
    ax.set_title(title or "Schedule (dashed line: start of the mirrored second half)", fontsize=10)
    fig.tight_layout()
    return fig


def problem_from_dict(data: dict[str, Any]) -> TournamentProblem:
    """Build a problem from a league file's contents (see README, section 3).

    "unavailable" is optional: a list of {"team": name or number from 1, "round": number from 1}.
    """
    teams = list(data["teams"])
    blocked = []
    for entry in data.get("unavailable", []):
        team = entry["team"]
        if isinstance(team, str):
            if team not in teams:
                raise ValueError(f"Unknown team in 'unavailable': {team}")
            index = teams.index(team)
        else:
            index = int(team) - 1
        blocked.append((index, int(entry["round"]) - 1))
    return TournamentProblem(teams, data["distance_matrix"], data.get("max_streak", 3),
                             data.get("penalty_weight"), unavailable=blocked)


def load_problem(dataset: Optional[str], team_count: int) -> TournamentProblem:
    if dataset:
        path = Path(dataset)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found: {path}")
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return problem_from_dict(data)
    teams = [f"Team {i + 1}" for i in range(team_count)]
    matrix = [[0 if i == j else 1 for j in range(team_count)] for i in range(team_count)]
    return TournamentProblem(teams, matrix, max_streak=3)

ALGORITHM_LABELS = {"ga": "GA", "sa": "MA + simulated annealing", "hill": "MA + hill climbing",
                    "tabu": "MA + tabu search", "great_deluge": "MA + great deluge",
                    "vns": "MA + variable neighbourhood search"}


def save_json(path: str, problem: TournamentProblem, baseline: Chromosome,
              baseline_score: Evaluation, results: dict[str, dict[str, Any]]) -> None:
    output = {
        "instance": {
            "teams": problem.teams, "team_count": problem.n,
            "round_count": 2 * (problem.n - 1),
            "max_streak": problem.max_streak,
            "penalty_weight": problem.penalty_weight,
            "unavailable": [{"team": problem.teams[t], "round": r + 1}
                            for t, r in sorted(problem.unavailable)],
            "dataset_note": "Bundled constant-distance examples are synthetic teaching datasets, not official benchmark files."
        },
        "baseline": {
            "fitness": baseline_score.fitness,
            "travel_distance": baseline_score.travel_distance,
            "streak_violations": baseline_score.streak_violations,
            "venue_conflicts": baseline_score.venue_conflicts,
            "schedule": problem.schedule_dict(baseline),
            "note": "Deterministic circle-method reference schedule; not a published optimum."
        },
        "algorithms": {}
    }
    for name, result in results.items():
        score = result["evaluation"]
        output["algorithms"][name] = {
            "fitness": score.fitness,
            "travel_distance": score.travel_distance,
            "streak_violations": score.streak_violations,
            "venue_conflicts": score.venue_conflicts,
            "generations_completed": result["generations_completed"],
            "fitness_evaluations": result["fitness_evaluations"],
            "execution_seconds": result["execution_seconds"],
            "valid_schedule": is_valid(problem.schedule_table(result["best_chromosome"])),
            "schedule": problem.schedule_dict(result["best_chromosome"]),
            "history": result["history"]
        }
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)

def main() -> None:
    parser = argparse.ArgumentParser(description="GA and five MA local-search variants for tournament scheduling.")
    parser.add_argument("--algorithm", choices=["ga", "sa", "tabu", "hill", "great_deluge", "vns", "all"], default="all")
    parser.add_argument("--teams", type=int, default=6)
    parser.add_argument("--dataset", type=str, default=None)
    parser.add_argument("--population", type=int, default=30)
    parser.add_argument("--generations", type=int, default=80)
    parser.add_argument("--elites", type=int, default=3)
    parser.add_argument("--crossover", type=float, default=0.90)
    parser.add_argument("--mutation", type=float, default=0.25)
    parser.add_argument("--local-steps", type=int, default=8)
    parser.add_argument("--hill-samples", type=int, default=5)
    parser.add_argument("--hill-sideways", type=int, default=2)
    parser.add_argument("--hill-best-improvement", action="store_true")
    parser.add_argument("--stall", type=int, default=30)
    parser.add_argument("--max-evals", type=int, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=str, default="results_comparison.json")
    parser.add_argument("--show-schedule", action="store_true",
                        help="print each best schedule as a team-by-round table and check it")
    parser.add_argument("--chart-dir", type=str, default=None,
                        help="save a coloured chart of each best schedule here (needs matplotlib)")
    args = parser.parse_args()

    try:
        problem = load_problem(args.dataset, args.teams)
        baseline = problem.baseline()
        baseline_score = problem.evaluate(baseline)
        selected = (["ga"] + list(MemeticAlgorithm.METHODS)
                    if args.algorithm == "all" else [args.algorithm])
        results = {}

        for name in selected:
            common = dict(
                problem=problem, population_size=args.population,
                generations=args.generations, elite_count=args.elites,
                crossover_rate=args.crossover, mutation_rate=args.mutation,
                stall_limit=args.stall, seed=args.seed,
                max_evaluations=args.max_evals
            )
            if name == "ga":
                algorithm = GeneticAlgorithm(**common)
                label = "GA"
            else:
                algorithm = MemeticAlgorithm(
                    **common, local_search=name,
                    local_search_steps=args.local_steps,
                    hill_samples=args.hill_samples,
                    hill_sideways=args.hill_sideways,
                    hill_first_improvement=not args.hill_best_improvement
                )
                label = ALGORITHM_LABELS[name]
            results[name] = algorithm.run()
            result = results[name]
            score = result["evaluation"]
            print(f"{label:36} fitness={score.fitness:10.2f} | "
                  f"travel={score.travel_distance:8.2f} | "
                  f"streak violations={score.streak_violations:3d} | "
                  + (f"venue conflicts={score.venue_conflicts:3d} | " if problem.unavailable else "")
                  + f"evaluations={result['fitness_evaluations']:7d} | "
                  f"time={result['execution_seconds']:.3f}s")
            if args.show_schedule:
                table = problem.schedule_table(result["best_chromosome"])
                print(format_schedule(table, problem.teams))
                print(f"valid mirrored double round-robin: {is_valid(table)}\n")
            if args.chart_dir:
                Path(args.chart_dir).mkdir(parents=True, exist_ok=True)
                figure = schedule_chart(problem, result["best_chromosome"],
                                        f"{label}: travel {score.travel_distance:g}, "
                                        f"f = {score.fitness:g}")
                figure.savefig(Path(args.chart_dir) / f"schedule_{name}.png", dpi=150)

        print(f"\n{'Baseline':36} "
              f"fitness={baseline_score.fitness:.2f} | "
              f"travel={baseline_score.travel_distance:.2f} | "
              f"streak violations={baseline_score.streak_violations}"
              + (f" | venue conflicts={baseline_score.venue_conflicts}" if problem.unavailable else ""))
        save_json(args.output, problem, baseline, baseline_score, results)
        print(f"\nDetailed schedules and histories saved to: {args.output}")
        if args.algorithm == "all":
            print("Note: local-search variants use extra fitness evaluations. "
                  "For a fair research comparison, report evaluation counts and "
                  "also run experiments with a matched evaluation budget.")
    except (ValueError, KeyError, json.JSONDecodeError, FileNotFoundError, ImportError) as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()
