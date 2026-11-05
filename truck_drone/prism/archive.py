"""Set of feasible, mutually non-dominated individuals."""


class ParetoArchive:
    def __init__(self):
        self.members = []

    def __len__(self):
        return len(self.members)

    def add(self, individual):
        if not individual.is_feasible():
            return False

        for member in self.members:
            if member.dominates(individual):
                return False
            if member.objectives == individual.objectives:
                return False

        kept = []
        for member in self.members:
            if not individual.dominates(member):
                kept.append(member)
        kept.append(individual)
        self.members = kept
        return True
