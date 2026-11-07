"""PRISM-HGS main loop."""

import random

from .archive import ParetoArchive
from .alns import random_removal, tw_insert, related_removal
from .decoder import Decoder
from .master import RoutePool
from .operators import OperatorSelector, crossover, mutate_routes, srex
from .population import Population

RANDOM = 0
RELATED = 1

class PrismHGS:
    def __init__(self, problem, seed, generations=3000, pop_size=100, crossover_rate=0.3,
                 alns_rate=0.2, alns_min=5, alns_max=15, alns_weight=10.0,
                 gap_rate=0.1, sp_every=1000, sp_time=2.0):
        self.problem = problem
        self.generations = generations
        self.pop_size = pop_size
        self.crossover_rate = crossover_rate
        self.rng = random.Random(seed)
        self.decoder = Decoder(problem)
        self.archive = ParetoArchive()
        self.selector = OperatorSelector(3)
        self.ids = list(problem.ids)
        
        self.alns_rate = alns_rate
        self.alns_min = alns_min
        self.alns_max = alns_max
        self.alns_weight = alns_weight
        self.destroy = OperatorSelector(2)
        
        self.gap_rate = gap_rate

        self.sp_every = sp_every
        self.sp_time = sp_time
        self.pool = RoutePool(problem, self.decoder)

    def run(self):
        population = Population(self.decoder, self.pop_size, self.rng)
        for member in population.members:
            self.archive.add(member)
            self.pool.add(member)

        steps = 0
        for generation in range(self.generations):
            for child in range(self.pop_size):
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

        return self.archive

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

        accepted = self.archive.add(offspring)
        if accepted:
            self.pool.add(offspring)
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
        accepted = self.archive.add(offspring)
        if accepted:
            self.pool.add(offspring)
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
        tw_insert(self.problem, routes, removed, self.alns_weight)
        
        return destroy
    
    
    def gap_step(self):
        ends = self.archive.gap_ends()
        start = self.rng.choice(ends)
        routes = []
        for route in start.routes:
            routes.append(route.copy())
        
        destroy = self.ruin_recreate(routes)

        offspring = self.decoder.decode_routes(routes)
        accepted = self.archive.add(offspring)
        if accepted:
            self.pool.add(offspring)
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
        child = self.decoder.decode_routes(routes)
        self.archive.add(child)
