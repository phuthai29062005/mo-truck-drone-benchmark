"""The population of giant tours and how parents are drawn from it."""


class Population:
    def __init__(self, decoder, size, rng):
        self.decoder = decoder
        self.rng = rng
        self.members = []
        for index in range(size):
            tour = self.varied_tour(index)
            self.members.append(decoder.decode(tour))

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
            return problem.customers[i]["ready_time"] + self.rng.uniform(-jitter, jitter)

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
