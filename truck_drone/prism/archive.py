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

    def gap_ends(self):
        members = []
        for member in self.members:
            members.append(member)
            
        def key(member):
            return member.objectives[0]
        
        members.sort(key=key)
        if len(members) < 2:
            return members
        
        best_area = None
        best_k = None
        for k in range(len(members) - 1):
            left = members[k].objectives
            right = members[k + 1].objectives
            
            area = (right[0] - left[0]) * (left[1] - right[1])
            if best_area is None or area > best_area:
                best_area = area
                best_k = k
        
        return [members[best_k], members[best_k + 1]]
    
    