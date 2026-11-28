"""MOEA/D with Tchebycheff decomposition (Zhang & Li, 2007) on the shared
truck-drone encoding.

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


def directions(n):
    """n evenly spaced weight vectors on the 2-objective simplex."""
    return [(i / (n-1), 1 - i / (n-1)) for i in range(n)]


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
    if len(pop) > 1:
        refs = directions(len(pop))
        neighbors = [sorted(range(len(pop)), key=lambda j: sum((a-b)**2 for a, b in zip(w, refs[j])))
                     [:min(20, len(pop))] for w in refs]
        ideal = [min(a.f[m] for a in pop) for m in range(2)]
        while remaining():
            order = list(range(len(pop)))
            rng.shuffle(order)
            for i in order:
                if not remaining():
                    break
                a, b = rng.sample(neighbors[i], 2)
                child = evaluate(encoding.offspring(pop[a].genome, pop[b].genome, rng))
                ideal = [min(ideal[m], child.f[m]) for m in range(2)]
                # Original Tchebycheff decomposition, zero weights replaced
                # by a small positive value; feasibility precedes scalar fitness.
                for j in neighbors[i]:
                    def scalar(x):
                        return max(max(w, 1e-6) * abs(f-z) for w, f, z in zip(refs[j], x.f, ideal))
                    if child.cv < pop[j].cv or (child.cv == pop[j].cv and scalar(child) <= scalar(pop[j])):
                        pop[j] = child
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
