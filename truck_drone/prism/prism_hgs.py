"""PRISM-HGS main loop (see docs/algorithm.md).

Each step is one of three moves on a parent drawn from the population:
  ALNS (20%)  ruin and recreate with a time-window aware insertion;
  Gap  (10%)  ruin and recreate an endpoint of the largest gap in the archive;
  Spread (5%) move customers off the longest route of the archive's
              min-makespan solution, min-max insertion with one idle truck;
  HGS  (65%)  optional SREX crossover, then one route mutation.
Every child is decoded (greedy plan, then Route DP if that plan is feasible)
and offered to the Pareto archive. Every `sp_every` steps an epsilon-
constrained set-partitioning master recombines archive routes.

The defaults are the final configuration used in the experiments. The
switches route_dp, dp_gate, jump, reach_penalty, dp_pick and spread_rate exist so the
contribution of each part can be measured (ablation).
"""

import random
import time

from .alns import minmax_insert, random_removal, related_removal, route_end, tw_insert
from .archive import ParetoArchive
from .decoder import Decoder, FrontDecoder
from .master import RoutePool
from .operators import OperatorSelector, mutate_routes, srex
from .population import Population

RANDOM = 0
RELATED = 1
SNAPSHOT_SECONDS = 5.0


class PrismHGS:
    def __init__(self, problem, seed, generations=3000, pop_size=100, crossover_rate=0.3,
                 alns_rate=0.2, alns_min=5, alns_max=15, alns_weight=10.0,
                 gap_rate=0.1, sp_every=1000, sp_time=2.0,
                 time_limit=None, max_evaluations=None,
                 route_dp=True, dp_gate=True, dp_pick="energy",
                 jump=True, reach_penalty=100000.0, spread_rate=0.05):
        """generations x pop_size caps the number of steps; time_limit (s) and
        max_evaluations (decodes) stop earlier when given.

        route_dp: decode with Route DP + Outer Split (else greedy only).
        dp_gate: run the DP only when the greedy plan is feasible.
        dp_pick: which solution of the combined DP front enters the population
                 ("energy", "makespan" or "random").
        jump, reach_penalty: handling of drone-only customers (variant B) in the
                 greedy decoder and in the insertion repair.
        spread_rate: share of steps that start from the archive's min-makespan
                 solution and move customers off its longest route (round 4;
                 0 gives v3).
        """
        self.problem = problem
        self.generations = generations
        self.pop_size = pop_size
        self.crossover_rate = crossover_rate
        self.rng = random.Random(seed)
        if route_dp:
            self.decoder = FrontDecoder(problem, self.rng, pick=dp_pick, gate=dp_gate, jump=jump)
        else:
            self.decoder = Decoder(problem, jump)
        self.archive = ParetoArchive()
        self.selector = OperatorSelector(3)
        self.ids = list(problem.ids)

        self.alns_rate = alns_rate
        self.alns_min = alns_min
        self.alns_max = alns_max
        self.alns_weight = alns_weight
        self.reach_penalty = reach_penalty
        self.destroy = OperatorSelector(2)
        self.gap_rate = gap_rate
        self.spread_rate = spread_rate

        self.sp_every = sp_every
        self.sp_time = sp_time
        self.pool = RoutePool(problem, self.decoder)

        self.time_limit = time_limit
        self.max_evaluations = max_evaluations
        self.history = []    # (seconds, steps, archive objectives) every SNAPSHOT_SECONDS
        self.steps = 0

    # ---- budget and bookkeeping ----

    def out_of_budget(self, steps, started):
        if self.time_limit is not None and time.perf_counter() - started >= self.time_limit:
            return True
        if self.max_evaluations is not None and steps >= self.max_evaluations:
            return True
        return False

    def snapshot(self, steps, started):
        points = sorted(m.objectives for m in self.archive.members)
        self.history.append((time.perf_counter() - started, steps, points))

    def offer(self, individual):
        """Add a decoded child to the archive, plus the rest of its Route DP front."""
        accepted = self.archive.add(individual)
        if accepted:
            self.pool.add(individual)
        if isinstance(self.decoder, FrontDecoder):
            for sibling in self.decoder.extras(self.archive):
                if self.archive.add(sibling):
                    accepted = True
        return accepted

    def copy_routes(self, routes):
        return [route.copy() for route in routes]

    # ---- main loop ----

    def run(self):
        started = time.perf_counter()
        population = Population(self.decoder, self.pop_size, self.rng, self.reach_penalty)
        for member in population.members:
            self.archive.add(member)
            self.pool.add(member)

        steps = self.pop_size
        next_snapshot = 0.0
        for generation in range(self.generations):
            for child in range(self.pop_size):
                if self.out_of_budget(steps, started):
                    return self.stop(steps, started)
                if time.perf_counter() - started >= next_snapshot:
                    self.snapshot(steps, started)
                    next_snapshot += SNAPSHOT_SECONDS
                r = self.rng.random()
                if r < self.alns_rate:
                    self.alns_step(population)
                elif r < self.alns_rate + self.gap_rate and len(self.archive) > 0:
                    self.gap_step()
                elif r < self.alns_rate + self.gap_rate + self.spread_rate and len(self.archive) > 0:
                    self.spread_step()
                else:
                    self.hgs_step(population)
                steps += 1
                if self.sp_every > 0 and steps % self.sp_every == 0:
                    self.sp_step()
        return self.stop(steps, started)

    def stop(self, steps, started):
        self.steps = steps
        self.snapshot(steps, started)
        return self.archive

    # ---- the three moves ----

    def hgs_step(self, population):
        parent, loser = population.tournament()
        if self.rng.random() < self.crossover_rate:
            mate, ignored = population.tournament()
            routes = srex(population.members[parent].routes, population.members[mate].routes,
                          self.ids, self.problem.dist, self.rng)
        else:
            routes = self.copy_routes(population.members[parent].routes)

        operator = self.selector.pick(self.rng)
        u = self.rng.choice(self.ids)
        v = self.rng.choice(self.ids)
        while v == u:
            v = self.rng.choice(self.ids)
        mutate_routes(routes, operator, u, v)

        offspring = self.decoder.decode_routes(routes)
        self.selector.update(operator, self.offer(offspring))
        if offspring.can_replace(population.members[loser]):
            population.replace(loser, offspring)

    def alns_step(self, population):
        parent, loser = population.tournament()
        routes = self.copy_routes(population.members[parent].routes)
        destroy = self.ruin_recreate(routes)

        offspring = self.decoder.decode_routes(routes)
        self.destroy.update(destroy, self.offer(offspring))
        if offspring.can_replace(population.members[loser]):
            population.replace(loser, offspring)

    def gap_step(self):
        start = self.rng.choice(self.archive.gap_ends())
        routes = self.copy_routes(start.routes)
        destroy = self.ruin_recreate(routes)

        offspring = self.decoder.decode_routes(routes)
        self.destroy.update(destroy, self.offer(offspring))

    def spread_step(self):
        """Remove q customers from the longest route (truck-only end time) of the
        archive's min-makespan solution; reinsert them with minmax_insert."""
        start = min(self.archive.members, key=lambda m: m.objectives[0])
        routes = [route for route in self.copy_routes(start.routes) if route]
        if len(routes) < self.problem.n_pairs:
            routes.append([])          # one idle truck may be opened
        longest = max(range(len(routes)), key=lambda r: route_end(self.problem, routes[r]) if routes[r] else 0.0)
        route = routes[longest]
        q = min(len(route), self.rng.randint(self.alns_min, self.alns_max))
        removed = self.rng.sample(route, q)
        for i in removed:
            route.remove(i)
        minmax_insert(self.problem, routes, removed, self.alns_weight, self.reach_penalty)
        self.offer(self.decoder.decode_routes(routes))

    def ruin_recreate(self, routes):
        q = self.rng.randint(self.alns_min, self.alns_max)
        destroy = self.destroy.pick(self.rng)
        if destroy == RANDOM:
            removed = random_removal(routes, q, self.rng)
        else:
            removed = related_removal(self.problem, routes, q, self.rng)
        tw_insert(self.problem, routes, removed, self.alns_weight, self.reach_penalty)
        return destroy

    # ---- epsilon set-partitioning master ----

    def sp_step(self):
        """Min-energy cover from the archive's routes under a makespan cap tau."""
        if len(self.archive) == 0:
            return
        ends = sorted(member.objectives[0] for member in self.archive.members)
        taus = ends + [(a + b) / 2 for a, b in zip(ends, ends[1:])]
        tau = self.rng.choice(taus)

        routes = self.pool.solve(self.ids, tau, self.sp_time)
        if routes is None:
            return
        self.offer(self.decoder.decode_routes(routes))
