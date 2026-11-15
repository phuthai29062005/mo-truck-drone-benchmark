"""PRISM-HGS main loop."""

import random
import time

from .archive import ParetoArchive
from .alns import random_removal, tw_insert, related_removal
from .decoder import Decoder, FrontDecoder
from .master import RoutePool
from .operators import OperatorSelector, crossover, mutate_routes, srex
from .population import Population

RANDOM = 0
RELATED = 1

class PrismHGS:
    def __init__(self, problem, seed, generations=3000, pop_size=100, crossover_rate=0.3,
                 alns_rate=0.2, alns_min=5, alns_max=15, alns_weight=10.0,
                 gap_rate=0.1, sp_every=1000, sp_time=2.0,
                 time_limit=None, max_evaluations=None, route_dp=False, dp_pick="random", dp_polish=False,
                 dp_gate=False, final_polish=0.0, sp_dp=False,
                 jump=False, reach_penalty=0.0):
        self.problem = problem
        self.generations = generations
        self.pop_size = pop_size
        self.crossover_rate = crossover_rate
        self.rng = random.Random(seed)
        if route_dp:
            self.decoder = FrontDecoder(problem, self.rng, pick=dp_pick, gate=dp_gate, jump=jump)
        else:
            self.decoder = Decoder(problem, jump)
        # Polish: the loop decodes greedily; Route DP re-plans archive entrants only.
        self.polisher = FrontDecoder(problem, self.rng, pick="energy") if dp_polish else None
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

        self.sp_every = sp_every
        self.sp_time = sp_time
        self.sp_dp = sp_dp
        if sp_dp:
            from .route_dp import RouteDP
            self.pool = RoutePool(problem, self.decoder, dp=RouteDP(problem, n_sites=2, cap=8))
        else:
            self.pool = RoutePool(problem, self.decoder)

        # Budget: stop at whichever comes first (None = no limit).
        self.time_limit = time_limit
        self.max_evaluations = max_evaluations
        self.history = []    # (seconds, steps, archive objectives) snapshots
        # Share of the time budget kept for a final, stronger Route DP pass on the archive.
        self.final_polish = final_polish

    def out_of_budget(self, steps, started):
        limit = self.time_limit
        if limit is not None and self.final_polish > 0:
            limit = limit * (1 - self.final_polish)
        if limit is not None and time.perf_counter() - started >= limit:
            return True
        if self.max_evaluations is not None and steps >= self.max_evaluations:
            return True
        return False

    def offer(self, individual):
        """Add a decoded child to the archive, plus its Route DP siblings."""
        accepted = self.archive.add(individual)
        if accepted:
            self.pool.add(individual)
        if isinstance(self.decoder, FrontDecoder):
            for sibling in self.decoder.extras(self.archive):
                if self.archive.add(sibling):
                    accepted = True
        if accepted and self.polisher is not None:
            self.polish(individual)
        return accepted

    def polish(self, individual):
        """Re-plan the routes of an archive entrant with Route DP; offer the whole front."""
        best = self.polisher.decode_routes(individual.routes)
        candidates = [best] + self.polisher.extras(self.archive)
        for candidate in candidates:
            if self.archive.add(candidate):
                self.pool.add(candidate)

    def snapshot(self, steps, started):
        points = sorted(m.objectives for m in self.archive.members)
        self.history.append((time.perf_counter() - started, steps, points))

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
                    self.steps = steps
                    self.finish(started)
                    self.snapshot(steps, started)
                    return self.archive
                if time.perf_counter() - started >= next_snapshot:
                    self.snapshot(steps, started)
                    next_snapshot += 5.0
                r = self.rng.random()
                if r < self.alns_rate:
                    self.alns_step(population)
                elif r < self.alns_rate + self.gap_rate and len(self.archive) > 0:
                    self.gap_step()
                else:
                    self.step(population)
                steps += 1
                if self.sp_every > 0 and steps % self.sp_every == 0:
                    self.sp_step()

        self.steps = steps
        self.finish(started)
        self.snapshot(steps, started)
        return self.archive

    def finish(self, started):
        """Final pass: re-plan every archive member with a stronger Route DP, within the budget."""
        if self.final_polish <= 0:
            return
        polisher = FrontDecoder(self.problem, self.rng, pick="energy", n_sites=5, cap=32)
        for member in sorted(self.archive.members, key=lambda m: m.objectives):
            if self.time_limit is not None and time.perf_counter() - started >= self.time_limit:
                break
            best = polisher.decode_routes(member.routes)
            for candidate in [best] + polisher.extras(self.archive):
                self.archive.add(candidate)

    def step(self, population):
        parent, loser = population.tournament()

        if self.rng.random() < self.crossover_rate:
            mate, ignored = population.tournament()
            routes = srex(population.members[parent].routes,
                          population.members[mate].routes,
                          self.ids, self.problem.dist, self.rng)
        else:
            routes = []
            for route in population.members[parent].routes:
                routes.append(route.copy())

        operator = self.selector.pick(self.rng)
        u = self.rng.choice(self.ids)
        v = self.rng.choice(self.ids)
        while v == u:
            v = self.rng.choice(self.ids)
        mutate_routes(routes, operator, u, v)
        offspring = self.decoder.decode_routes(routes)

        accepted = self.offer(offspring)
        self.selector.update(operator, accepted)

        if offspring.can_replace(population.members[loser]):
            population.replace(loser, offspring)
            

    def alns_step(self, population):
        parent, loser = population.tournament()
        routes = []
        for route in population.members[parent].routes:
            routes.append(route.copy())
        
        destroy = self.ruin_recreate(routes)

        offspring = self.decoder.decode_routes(routes)
        accepted = self.offer(offspring)
        self.destroy.update(destroy, accepted)

        if offspring.can_replace(population.members[loser]):
            population.replace(loser, offspring)
            
    def ruin_recreate(self, routes):
        q = self.rng.randint(self.alns_min, self.alns_max)
        destroy = self.destroy.pick(self.rng)
        if destroy == RANDOM:
            removed = random_removal(routes, q, self.rng)
        else:
            removed = related_removal(self.problem, routes, q, self.rng)
        tw_insert(self.problem, routes, removed, self.alns_weight, self.reach_penalty)
        
        return destroy
    
    
    def gap_step(self):
        ends = self.archive.gap_ends()
        start = self.rng.choice(ends)
        routes = []
        for route in start.routes:
            routes.append(route.copy())
        
        destroy = self.ruin_recreate(routes)

        offspring = self.decoder.decode_routes(routes)
        accepted = self.offer(offspring)
        self.destroy.update(destroy, accepted)

    def sp_step(self):
        if len(self.archive) == 0:
            return
        ends = []
        for member in self.archive.members:
            ends.append(member.objectives[0])
        ends.sort()

        taus = []
        for k in range(len(ends)):
            taus.append(ends[k])
        for k in range(len(ends) - 1):
            taus.append((ends[k] + ends[k + 1]) / 2)
        tau = self.rng.choice(taus)

        routes = self.pool.solve(self.ids, tau, self.sp_time)
        if routes is None:
            return
        if self.sp_dp:
            child = self.build_planned(routes)
        else:
            child = self.decoder.decode_routes(routes)
        self.offer(child)

    def build_planned(self, chosen):
        """An Individual from (route, plan) pairs picked by the master."""
        from .individual import Individual
        plans = []
        blocks = []
        for k, (route, (nodes, segments)) in enumerate(chosen):
            plans.append({"pair_id": k + 1, "truck_route": list(nodes),
                          "segments": [dict(seg) for seg in segments]})
            blocks.append(route)
        result = self.problem.simulate(plans, schedule=True)
        tour = [i for block in blocks for i in block]
        return Individual(tour, result, blocks)
