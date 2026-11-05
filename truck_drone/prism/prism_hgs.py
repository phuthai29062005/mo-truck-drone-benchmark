"""PRISM-HGS main loop."""

import random

from .archive import ParetoArchive
from .decoder import Decoder
from .operators import OperatorSelector, crossover, mutate_routes, srex
from .population import Population



class PrismHGS:
    def __init__(self, problem, seed, generations=3000, pop_size=100, crossover_rate=0.3):
        self.problem = problem
        self.generations = generations
        self.pop_size = pop_size
        self.crossover_rate = crossover_rate
        self.rng = random.Random(seed)
        self.decoder = Decoder(problem)
        self.archive = ParetoArchive()
        self.selector = OperatorSelector(3)
        self.ids = list(problem.ids)

    def run(self):
        population = Population(self.decoder, self.pop_size, self.rng)
        for member in population.members:
            self.archive.add(member)

        for generation in range(self.generations):
            for child in range(self.pop_size):
                self.step(population)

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
        self.selector.update(operator, accepted)

        if offspring.can_replace(population.members[loser]):
            population.replace(loser, offspring)