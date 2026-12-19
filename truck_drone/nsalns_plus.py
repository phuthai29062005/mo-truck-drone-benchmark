"""NSALNS+: the NSALNS re-implementation (truck_drone/nsalns.py, Peng et al.
2025) with four changes that fix why it ends far from good solutions here.
The ALNS framework is unchanged: four operators, roulette wheel, scores
beta = 18/12/7/3, weight update Eq. (25)-(26), acceptance Eq. (27) with
p_omega = 0.15, and the non-dominated set S.

Changes (nothing is taken from PRISM-HGS):
1. Number of K-means clusters = the fewest trucks the capacity allows,
   ceil(total demand / capacity), instead of all 25 trucks; the other trucks
   stay empty and the time-window repair may use them.
2. Drone customers at the start: chosen by the savings rule of Murray & Chu
   (2015), largest truck-distance saving first, instead of a random 30 %.
3. op1 relocates a customer to its cheapest place in any route (the original
   only moves it inside its own route, at random), and op2 swaps two truck
   customers of two different routes (the original swaps inside one route).
   Without inter-route moves the search cannot empty a truck.
4. op3 either moves a sortie (original Fig. 7) or switches one customer
   between truck and drone, so the drone assignment is no longer fixed.
"""

import math

from .nsalns import DRONE, TRUCK, NSALNS, kmeans

CANDIDATES = 8      # places checked by op1, cheapest first


class NSALNSPlus(NSALNS):

    def initial(self):
        p = self.problem
        demand = 0.0
        for c in p.ids:
            demand += p.customers[c]["demand"]
        clusters_wanted = max(1, min(self.m, math.ceil(demand / p.capacity)))
        points = {}
        for c in p.ids:
            points[c] = (p.customers[c]["x"], p.customers[c]["y"])
        clusters = kmeans(points, clusters_wanted, self.rng)
        while len(clusters) < self.m:
            clusters.append([])
        self.fix_capacity(clusters)
        solution = []
        for group in clusters:
            trucks = []
            for c in group:
                if c not in p.forced:
                    trucks.append(c)
            trucks.sort(key=lambda c: p.customers[c]["due_time"])
            items = []
            for c in trucks:
                items.append((TRUCK, c))
            solution.append(items)
        self.fix_time(solution)
        for k in range(len(clusters)):
            for c in sorted(clusters[k], key=lambda c: p.customers[c]["due_time"]):
                if c in p.forced:
                    self.place_drone(solution, k, c)
        if p.forced:
            self.fix_time(solution)
        # Change 2: savings rule (Murray & Chu 2015) instead of a random share.
        for saving, k, c in self.savings(solution):
            if (TRUCK, c) in solution[k]:
                self.try_drone(solution, k, c)
        return self.adjust(solution)

    def savings(self, solution):
        """(saving, route, customer) for every eligible truck customer, largest first."""
        p = self.problem
        d = p.dist
        found = []
        for k in range(len(solution)):
            trucks = []
            for kind, c in solution[k]:
                if kind == TRUCK:
                    trucks.append(c)
            for q in range(len(trucks)):
                c = trucks[q]
                if c not in p.eligible:
                    continue
                before = trucks[q - 1] if q > 0 else 0
                after = trucks[q + 1] if q + 1 < len(trucks) else 0
                found.append((d[before, c] + d[c, after] - d[before, after], k, c))
        found.sort(reverse=True)
        return found

    def op1_relocate(self, solution):
        """Change 3: move one truck customer to a cheap place in any route.

        The places are tried from the cheapest added distance up (at most
        CANDIDATES of them); the first one that does not make that route later
        or shorter of battery is taken, as an insertion with a feasibility check
        (Ropke & Pisinger 2006). If none passes, the cheapest place is used.
        """
        p = self.problem
        d = p.dist
        filled = []
        for k in range(len(solution)):
            if any(kind == TRUCK for kind, _ in solution[k]):
                filled.append(k)
        if not filled:
            return None
        k = self.rng.choice(filled)
        trucks = []
        for q in range(len(solution[k])):
            if solution[k][q][0] == TRUCK:
                trucks.append(q)
        q = self.rng.choice(trucks)
        kind, c = solution[k].pop(q)
        places = []
        for r in range(len(solution)):
            items = solution[r]
            if self.route_load(items) + p.customers[c]["demand"] > p.capacity:
                continue
            stops = [0]
            for kind2, j in items:
                if kind2 == TRUCK:
                    stops.append(j)
            stops.append(0)
            spots = [0]
            for q2 in range(len(items)):
                if items[q2][0] == TRUCK:
                    spots.append(q2 + 1)
            for s in range(len(spots)):
                added = d[stops[s], c] + d[c, stops[s + 1]] - d[stops[s], stops[s + 1]]
                places.append((added, r, spots[s]))
        if not places:
            solution[k].insert(q, (kind, c))
            return None
        places.sort()
        chosen = places[0]
        checked = {}
        for added, r, spot in places[:CANDIDATES]:
            if r not in checked:
                checked[r] = self.route_check(solution[r])
            trial = solution[r][:spot] + [(TRUCK, c)] + solution[r][spot:]
            late, short = self.route_check(trial)
            if late <= checked[r][0] + 1e-9 and short <= checked[r][1] + 1e-9:
                chosen = (added, r, spot)
                break
        added, r, spot = chosen
        solution[r].insert(spot, (TRUCK, c))
        return solution

    def op2_swap(self, solution):
        """Change 3: swap two truck customers of two different routes."""
        p = self.problem
        filled = []
        for k in range(len(solution)):
            if any(kind == TRUCK for kind, _ in solution[k]):
                filled.append(k)
        if len(filled) < 2:
            return NSALNS.op2_swap(self, solution)
        a, b = self.rng.sample(filled, 2)
        qa = self.rng.choice([q for q in range(len(solution[a])) if solution[a][q][0] == TRUCK])
        qb = self.rng.choice([q for q in range(len(solution[b])) if solution[b][q][0] == TRUCK])
        ca = solution[a][qa][1]
        cb = solution[b][qb][1]
        load_a = self.route_load(solution[a]) - p.customers[ca]["demand"] + p.customers[cb]["demand"]
        load_b = self.route_load(solution[b]) - p.customers[cb]["demand"] + p.customers[ca]["demand"]
        if load_a > p.capacity or load_b > p.capacity:
            return None
        solution[a][qa] = (TRUCK, cb)
        solution[b][qb] = (TRUCK, ca)
        return solution

    def op3_move_sortie(self, solution):
        """Change 4: half of the time switch one customer between truck and drone."""
        if self.rng.random() < 0.5:
            return NSALNS.op3_move_sortie(self, solution)
        p = self.problem
        choices = []
        for k in range(len(solution)):
            for kind, c in solution[k]:
                if c in p.eligible and c not in p.forced:
                    choices.append((k, kind, c))
        if not choices:
            return None
        k, kind, c = self.rng.choice(choices)
        if kind == DRONE:
            q = solution[k].index((DRONE, c))
            solution[k][q] = (TRUCK, c)          # the truck now visits c on that gap
            return solution
        if self.try_drone(solution, k, c):
            return solution
        return None


def optimize(problem, seed=1, time_limit=60.0, max_iterations=None):
    return NSALNSPlus(problem, seed=seed, time_limit=time_limit, max_iterations=max_iterations).run()
