"""NSGA-II (Deb et al., 2002) on the shared truck-drone encoding.

Split out of the former truck_drone/algorithms.py without changing the search:
same random calls, same results for the same seed.
"""

import math
import random
import time
from dataclasses import dataclass

from .encoding import Encoding


@dataclass
class Individual:
    genome: object
    evaluation: object

    @property
    def f(self):
        return self.evaluation.objectives

    @property
    def cv(self):
        return self.evaluation.violation


def dominates(a, b):
    """Constrained domination: smaller violation wins, then Pareto domination."""
    if a.cv != b.cv:
        return a.cv < b.cv
    return all(x <= y for x, y in zip(a.f, b.f)) and any(x < y for x, y in zip(a.f, b.f))


def nondominated_sort(pop):
    counts, dominated = [0]*len(pop), [[] for _ in pop]
    for i, a in enumerate(pop):
        for j in range(i+1, len(pop)):
            if dominates(a, pop[j]):
                dominated[i].append(j)
                counts[j] += 1
            elif dominates(pop[j], a):
                dominated[j].append(i)
                counts[i] += 1
    front = [i for i, c in enumerate(counts) if c == 0]
    result = []
    while front:
        result.append(front)
        nxt = []
        for i in front:
            for j in dominated[i]:
                counts[j] -= 1
                if counts[j] == 0:
                    nxt.append(j)
        front = nxt
    return result


def crowding(pop, front):
    distances = {i: 0.0 for i in front}
    for m in range(2):
        ordered = sorted(front, key=lambda i: pop[i].f[m])
        span = pop[ordered[-1]].f[m] - pop[ordered[0]].f[m]
        if span <= 1e-12:
            continue
        distances[ordered[0]] = distances[ordered[-1]] = math.inf
        for prev, i, nxt in zip(ordered, ordered[1:], ordered[2:]):
            distances[i] += (pop[nxt].f[m] - pop[prev].f[m]) / span
    return distances


def survival(pop, size):
    """Fill by non-dominated fronts; the last front is cut by crowding distance."""
    selected = []
    for front in nondominated_sort(pop):
        if len(selected) + len(front) <= size:
            selected.extend(front)
            if len(selected) == size:
                break
        else:
            dist = crowding(pop, front)
            selected.extend(sorted(front, key=lambda i: dist[i], reverse=True)[:size-len(selected)])
            break
    return [pop[i] for i in selected]


def optimize(problem, population_size=100, max_evaluations=500000, time_limit=600.0, seed=42):
    if population_size < 2 or max_evaluations < population_size:
        raise ValueError("population_size >= 2 and max_evaluations >= population_size required")
    if time_limit <= 0 or not math.isfinite(time_limit):
        raise ValueError("time_limit must be finite and positive")
    started, rng, encoding = time.perf_counter(), random.Random(seed), Encoding(problem)
    errors = problem.preflight()
    if errors:
        return dict(status="infeasible_precheck", diagnostics=errors, pareto_front=[],
                    n_evaluations=0, runtime_seconds=time.perf_counter()-started)
    archive, evaluations, best = [], 0, None

    def evaluate(genome):
        nonlocal evaluations, best, archive
        individual = Individual(genome, encoding.decode(genome))
        evaluations += 1
        if best is None or individual.cv < best.cv:
            best = individual
        if individual.cv == 0:
            if not any(a.f == individual.f or dominates(a, individual) for a in archive):
                archive = [a for a in archive if not dominates(individual, a)] + [individual]
        return individual

    def remaining():
        return evaluations < max_evaluations and time.perf_counter()-started < time_limit

    pop = []
    for i in range(population_size):
        if not remaining():
            break
        pop.append(evaluate(encoding.initial(rng, i)))
    generations = 0
    while remaining():
        ranks, distances = {}, {}
        for rank, front in enumerate(nondominated_sort(pop)):
            ranks.update({i: rank for i in front})
            distances.update(crowding(pop, front))

        def tournament():
            # Binary tournament on (rank, -crowding distance); ties broken at random.
            a, b = rng.randrange(len(pop)), rng.randrange(len(pop))
            ka = (ranks[a], -distances[a])
            kb = (ranks[b], -distances[b])
            return pop[a if ka < kb or (ka == kb and rng.random() < .5) else b]
        offspring = []
        while len(offspring) < population_size and remaining():
            a, b = tournament(), tournament()
            offspring.append(evaluate(encoding.offspring(a.genome, b.genome, rng)))
        pop = survival(pop + offspring, len(pop))
        generations += 1
    front = []
    for i, a in enumerate(sorted(archive, key=lambda a: a.f), 1):
        front.append(dict(id=i, **a.evaluation.solution))
    result = dict(status="ok" if front else "no_feasible_solution", pareto_front=front,
                  n_evaluations=evaluations, generations=generations,
                  runtime_seconds=time.perf_counter()-started)
    if not front and best is not None:
        result.update(best_constraint_violation=best.cv, diagnostics=best.evaluation.errors)
    return result
