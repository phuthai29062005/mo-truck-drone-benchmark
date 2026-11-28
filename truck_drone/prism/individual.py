"""One candidate solution: a giant tour and its evaluation."""


class Individual:
    def __init__(self, tour, result, routes):
        self.tour = tour
        self.result = result
        self.routes = routes
        self.violation = result.violation
        self.objectives = result.objectives

    def is_feasible(self):
        return self.violation == 0

    def better_than(self, other):
        if self.violation < other.violation:
            return True
        if self.violation > other.violation:
            return False
        return self.objectives[0] < other.objectives[0]

    def dominates(self, other):
        a = self.objectives
        b = other.objectives
        if a[0] <= b[0] and a[1] <= b[1]:
            if a[0] < b[0] or a[1] < b[1]:
                return True
        return False

    def can_replace(self, other):
        if not self.is_feasible() or not other.is_feasible():
            return self.better_than(other)
        return self.dominates(other)
