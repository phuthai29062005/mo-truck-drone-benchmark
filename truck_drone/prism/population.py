"""The population of giant tours and how parents are drawn from it."""

from .alns import tw_insert

INSERT_WEIGHT = 10.0    # the same tardiness weight the ALNS repair uses


class Population:
    def __init__(self, decoder, size, rng, reach_penalty=0.0):
        self.decoder = decoder
        self.reach_penalty = reach_penalty
        self.rng = rng
        self.members = []
        for index in range(size):
            tour = self.varied_tour(index)
            self.members.append(self.build(tour))

    def build(self, tour):
        # Insert customers one by one into empty routes, watching time windows.
        problem = self.decoder.problem
        routes = []
        for k in range(problem.n_pairs):
            routes.append([])
        tw_insert(problem, routes, tour, INSERT_WEIGHT, self.reach_penalty)
        return self.decoder.decode_routes(routes)

    def __len__(self):
        return len(self.members)

    def varied_tour(self, index):
        problem = self.decoder.problem
        tour = []
        for i in problem.ids:
            tour.append(i)

        if index % 5 == 4:
            self.rng.shuffle(tour)
            return tour

        jitter = (index % 5) * 4.0

        def key(i):
            return problem.customers[i]["due_time"] + self.rng.uniform(-jitter, jitter)

        tour.sort(key=key)
        return tour

    def tournament(self):
        a = self.rng.randrange(len(self.members))
        b = self.rng.randrange(len(self.members))
        if self.members[a].better_than(self.members[b]):
            return a, b
        return b, a

    def replace(self, index, individual):
        self.members[index] = individual
