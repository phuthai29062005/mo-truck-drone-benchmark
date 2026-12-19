"""NSGA-II+, NSGA-III+ and MOEA/D+: the three baselines made stronger with
techniques taken from the VRPTW / truck-drone literature only. Nothing here is
taken from PRISM-HGS (no Route DP, no SREX, no ALNS, no PRISM decoder).

The selection part of each algorithm is the original one and is imported
unchanged from truck_drone/algorithms.py (non-dominated sorting, crowding
distance, NSGA-III reference directions, Tchebycheff).

What is new, and where it comes from:
- Solution = list of truck routes (Ombuki et al. 2006; Tan et al. 2006;
  Garcia-Najera & Bullinaria 2011), not a permutation plus a truck gene.
- Initial population: a quarter by Solomon's I1 insertion heuristic with random
  parameters (Solomon 1987), the rest by random-order cheapest feasible insertion
  (feasible random start, Garcia-Najera & Bullinaria 2011).
- Crossover: Best Cost Route Crossover, BCRC (Ombuki et al. 2006).
- Mutation: constrained route reversal of 2-3 customers (Ombuki et al. 2006),
  probability 0.1 (Garcia-Najera & Bullinaria 2011 use mu = 0.1).
- Local search on distance with probability 0.4 (Pan et al. 2026), moves
  relocate / exchange / 2-opt on the 10 nearest customers (granular
  neighbourhoods, Toth & Vigo 2003).
- Drones: route first, then the savings rule of Murray & Chu (2015): a truck
  customer becomes a drone customer (launch at the previous stop, recovery at
  the next stop) when that lowers the energy, the battery allows it, the
  route's tardiness does not grow and the makespan does not grow.
  Drone-only customers (variant B) are always served by drone.
- MOEA/D: a child replaces at most nr = 2 neighbours (Li & Zhang 2009).
"""

import math
import random
import time

from .algorithms import crowding, directions, dominates, nondominated_sort, survival

MUTATION_RATE = 0.1        # Garcia-Najera & Bullinaria (2011), mu = 0.1
LOCAL_SEARCH_RATE = 0.4    # Pan et al. (2026)
NEIGHBOURS = 10            # granular neighbourhood size (Toth & Vigo 2003)
MAX_REPLACE = 2            # MOEA/D nr (Li & Zhang 2009)
MOEAD_NEIGHBOURS = 20      # same T as the original baseline
SITES_TRIED = 2            # flexible sites tried as landing point of a drone-only customer
GAPS_TRIED = 6             # gaps tried for a drone-only customer


class Individual:
    """Truck routes (lists of customers) and their evaluation."""

    def __init__(self, routes, evaluation):
        self.routes = routes
        self.evaluation = evaluation

    @property
    def f(self):
        return self.evaluation.objectives

    @property
    def cv(self):
        return self.evaluation.violation


# ------------------------------------------------------------------ truck view --

class TruckView:
    """Truck-only schedule of routes, used by construction, crossover and local search.

    Every customer is treated as a truck stop here. Which customers the drone
    serves is decided afterwards, in decode().
    """

    def __init__(self, problem):
        self.problem = problem
        p = problem.p
        self.factor = p["detour_factor"] / p["truck_speed"]
        self.nearest = {}
        for i in problem.ids:
            others = []
            for j in problem.ids:
                if j != i:
                    others.append(j)
            others.sort(key=lambda j: problem.dist[i, j])
            self.nearest[i] = others[:NEIGHBOURS]

    def route_info(self, route):
        """(load, tardiness, end time, distance) of one truck route."""
        problem = self.problem
        load = 0.0
        late = 0.0
        clock = 0.0
        distance = 0.0
        previous = 0
        for i in route:
            c = problem.customers[i]
            load += c["demand"]
            distance += problem.dist[previous, i]
            clock += problem.dist[previous, i] * self.factor
            start = max(clock, c["ready_time"])
            late += max(0.0, start - c["due_time"])
            clock = start + c["service_time"]
            previous = i
        distance += problem.dist[previous, 0]
        clock += problem.dist[previous, 0] * self.factor
        return load, late, clock, distance

    def total(self, routes):
        """(total tardiness, total distance, overload) of a solution."""
        late = 0.0
        distance = 0.0
        over = 0.0
        for route in routes:
            load, route_late, end, route_distance = self.route_info(route)
            late += route_late
            distance += route_distance
            over += max(0.0, load - self.problem.capacity)
        return late, distance, over

    def schedule(self, route):
        """Service start times of a truck route."""
        problem = self.problem
        starts = []
        clock = 0.0
        previous = 0
        for i in route:
            c = problem.customers[i]
            clock += problem.dist[previous, i] * self.factor
            start = max(clock, c["ready_time"])
            starts.append(start)
            clock = start + c["service_time"]
            previous = i
        return starts

    def insertion_delta(self, route, starts, u, position):
        """Added tardiness and push forward of the next customer when u is put at
        `position` (Solomon 1987 push-forward check: later customers are
        updated only while their start time actually moves)."""
        problem = self.problem
        c = problem.customers[u]
        if position == 0:
            previous = 0
            depart = 0.0
        else:
            previous = route[position - 1]
            depart = starts[position - 1] + problem.customers[previous]["service_time"]
        start_u = max(depart + problem.dist[previous, u] * self.factor, c["ready_time"])
        added_late = max(0.0, start_u - c["due_time"])
        clock = start_u + c["service_time"]
        previous = u
        push_next = 0.0
        for k in range(position, len(route)):
            j = route[k]
            cj = problem.customers[j]
            new_start = max(clock + problem.dist[previous, j] * self.factor, cj["ready_time"])
            if k == position:
                push_next = new_start - starts[k]
            if new_start <= starts[k] + 1e-12:
                break
            added_late += max(0.0, new_start - cj["due_time"]) - max(0.0, starts[k] - cj["due_time"])
            clock = new_start + cj["service_time"]
            previous = j
        return added_late, push_next

    def best_insertion(self, routes, u, late_budget):
        """Cheapest place for customer u. Returns (route index, position) or None.

        A place is allowed when the route's load stays within capacity and the
        solution's total tardiness stays within late_budget. Among allowed
        places the one with the smallest added distance wins.
        """
        problem = self.problem
        demand = problem.customers[u]["demand"]
        infos = []
        starts_of = []
        late_now = 0.0
        for route in routes:
            info = self.route_info(route)
            infos.append(info)
            starts_of.append(self.schedule(route))
            late_now += info[1]
        best = None
        best_cost = math.inf
        for r in range(len(routes)):
            route = routes[r]
            load, late, end, distance = infos[r]
            if load + demand > problem.capacity:
                continue
            for position in range(len(route) + 1):
                before = route[position - 1] if position > 0 else 0
                after = route[position] if position < len(route) else 0
                added = problem.dist[before, u] + problem.dist[u, after] - problem.dist[before, after]
                if added >= best_cost:
                    continue
                added_late = self.insertion_delta(route, starts_of[r], u, position)[0]
                if late_now + added_late > late_budget + 1e-9:
                    continue
                best = (r, position)
                best_cost = added
        return best

    def insert(self, routes, u, late_budget):
        """Insert u at its cheapest allowed place; open a new route if none
        (Ombuki et al. 2006); if the fleet is full, take the least-late place."""
        place = self.best_insertion(routes, u, late_budget)
        if place is not None:
            r, position = place
            routes[r].insert(position, u)
            return
        if len(routes) < self.problem.n_pairs:
            routes.append([u])
            return
        place = self.best_insertion(routes, u, math.inf)
        if place is None:          # every route is full: put u on the lightest one
            lightest = 0
            for r in range(len(routes)):
                if self.route_info(routes[r])[0] < self.route_info(routes[lightest])[0]:
                    lightest = r
            routes[lightest].append(u)
            return
        r, position = place
        routes[r].insert(position, u)


# ---------------------------------------------------------- initial solutions --

def solomon_i1(view, rng):
    """Solomon (1987) I1 insertion heuristic with randomly drawn parameters.

    A route is seeded with the unrouted customer farthest from the depot (or,
    at random, the one with the earliest due time). Then, repeatedly, for each
    unrouted customer u the best place is the one with the least
        c1 = alpha1 * (d(i,u) + d(u,j) - mu * d(i,j)) + alpha2 * (push forward of j),
    and the customer with the largest c2 = lambda * d(0,u) - c1 is inserted.
    Only places that keep every customer of the route on time are used.
    """
    problem = view.problem
    alpha1 = rng.choice([0.5, 1.0])
    alpha2 = 1.0 - alpha1
    mu = 1.0
    lam = rng.choice([1.0, 2.0])
    seed_by_due = rng.random() < 0.5
    unrouted = list(problem.ids)
    routes = []
    while unrouted:
        if len(routes) == problem.n_pairs:
            for u in unrouted:
                view.insert(routes, u, problem.eps_L)
            break
        if seed_by_due:
            seed = min(unrouted, key=lambda u: problem.customers[u]["due_time"])
        else:
            seed = max(unrouted, key=lambda u: problem.dist[0, u])
        unrouted.remove(seed)
        route = [seed]
        while True:
            load, late, end, distance = view.route_info(route)
            starts = view.schedule(route)
            best_u = None
            best_c2 = -math.inf
            best_position = None
            for u in unrouted:
                if load + problem.customers[u]["demand"] > problem.capacity:
                    continue
                best_c1 = math.inf
                position_c1 = None
                for position in range(len(route) + 1):
                    before = route[position - 1] if position > 0 else 0
                    after = route[position] if position < len(route) else 0
                    added_late, push_next = view.insertion_delta(route, starts, u, position)
                    if added_late > 1e-9:
                        continue
                    c11 = problem.dist[before, u] + problem.dist[u, after] - mu * problem.dist[before, after]
                    c12 = push_next if after != 0 else 0.0
                    c1 = alpha1 * c11 + alpha2 * c12
                    if c1 < best_c1:
                        best_c1 = c1
                        position_c1 = position
                if position_c1 is None:
                    continue
                c2 = lam * problem.dist[0, u] - best_c1
                if c2 > best_c2:
                    best_c2 = c2
                    best_u = u
                    best_position = position_c1
            if best_u is None:
                break
            route.insert(best_position, best_u)
            unrouted.remove(best_u)
        routes.append(route)
    return routes


def random_insertion(view, rng):
    """Random customer order, each customer put at its cheapest feasible place."""
    order = list(view.problem.ids)
    rng.shuffle(order)
    routes = []
    for u in order:
        view.insert(routes, u, view.problem.eps_L)
    return routes


# ------------------------------------------------------------------ variation --

def bcrc(view, routes_a, routes_b, rng):
    """Best Cost Route Crossover (Ombuki et al. 2006).

    Take a random route of parent B, remove its customers from a copy of
    parent A, and put them back one by one at their cheapest feasible place.
    """
    child = []
    for route in routes_a:
        child.append(list(route))
    donor = rng.choice(routes_b)
    removed = set(donor)
    cleaned = []
    for route in child:
        kept = []
        for i in route:
            if i not in removed:
                kept.append(i)
        if kept:
            cleaned.append(kept)
    order = list(donor)
    rng.shuffle(order)
    budget = max(view.problem.eps_L, view.total(cleaned)[0])
    for u in order:
        view.insert(cleaned, u, budget)
    return cleaned


def route_reversal(view, routes, rng):
    """Constrained route reversal (Ombuki et al. 2006): reverse 2-3 consecutive
    customers of one route; undo it if the route becomes later or overloaded."""
    candidates = []
    for r in range(len(routes)):
        if len(routes[r]) >= 2:
            candidates.append(r)
    if not candidates:
        return
    r = rng.choice(candidates)
    route = routes[r]
    length = min(len(route), rng.choice([2, 3]))
    start = rng.randrange(len(route) - length + 1)
    before = view.route_info(route)[1]
    trial = route[:start] + list(reversed(route[start:start + length])) + route[start + length:]
    if view.route_info(trial)[1] <= before + 1e-9:
        routes[r] = trial


def local_search(view, routes, max_moves=200):
    """First-improvement descent on total distance with three granular moves:
    relocate u after v, exchange u and v, 2-opt inside one route.

    A move is kept only if every route stays within capacity and the total
    tardiness stays within max(eps_L, current tardiness).
    """
    problem = view.problem
    infos = []
    late_total = 0.0
    for route in routes:
        info = view.route_info(route)
        infos.append(info)
        late_total += info[1]
    budget = max(problem.eps_L, late_total)
    state = {"late": late_total}
    moves = 0
    improved = True
    while improved and moves < max_moves:
        improved = False
        where = locate(routes)
        for u in problem.ids:
            for v in view.nearest[u]:
                if try_move(view, routes, infos, state, where, u, v, budget):
                    moves += 1
                    improved = True
                    where = locate(routes)
                    break
            if moves >= max_moves:
                break
    cleaned = []
    for route in routes:
        if route:
            cleaned.append(route)
    routes[:] = cleaned


def locate(routes):
    where = {}
    for r in range(len(routes)):
        for position in range(len(routes[r])):
            where[routes[r][position]] = (r, position)
    return where


def try_move(view, routes, infos, state, where, u, v, budget):
    """Try relocate, exchange and 2-opt for the pair (u, v). True if one improved.

    infos[r] = route_info of route r and state["late"] = total tardiness; both
    are updated when a move is kept.
    """
    problem = view.problem
    ru, pu = where[u]
    rv, pv = where[v]
    candidates = []

    # relocate: u goes right after v
    if ru == rv:
        route = list(routes[ru])
        route.remove(u)
        route.insert(route.index(v) + 1, u)
        candidates.append({ru: route})
    else:
        a = list(routes[ru])
        a.remove(u)
        b = list(routes[rv])
        b.insert(pv + 1, u)
        candidates.append({ru: a, rv: b})

    # exchange u and v
    if ru == rv:
        route = list(routes[ru])
        route[pu], route[pv] = route[pv], route[pu]
        candidates.append({ru: route})
    else:
        a = list(routes[ru])
        b = list(routes[rv])
        a[pu] = v
        b[pv] = u
        candidates.append({ru: a, rv: b})

    # 2-opt inside one route: reverse the part between u and v
    if ru == rv:
        first = min(pu, pv)
        last = max(pu, pv)
        route = list(routes[ru])
        route[first:last + 1] = reversed(route[first:last + 1])
        candidates.append({ru: route})

    for change in candidates:
        gain = 0.0
        late = state["late"]
        ok = True
        new_infos = {}
        for r in change:
            info = view.route_info(change[r])
            new_infos[r] = info
            if info[0] > problem.capacity + 1e-9:
                ok = False
                break
            gain += infos[r][3] - info[3]
            late += info[1] - infos[r][1]
        if ok and gain > 1e-6 and late <= budget + 1e-9:
            for r in change:
                routes[r] = change[r]
                infos[r] = new_infos[r]
            state["late"] = late
            return True
    return False


# --------------------------------------------------------------------- decode --

class DroneDecoder:
    """Route first, drones second (savings rule of Murray & Chu 2015)."""

    def __init__(self, problem, view):
        self.problem = problem
        self.view = view

    def nearest_sites(self, source, customer):
        problem = self.problem
        sites = list(problem.flex)
        sites.sort(key=lambda f: problem.dist[source, f] + problem.dist[customer, f])
        return sites[:SITES_TRIED]

    def build(self, pair_id, route, drones, sites):
        """Simulator route. drones = customers served by drone; sites[j] = landing
        site of drone customer j when it cannot land at the next truck stop."""
        nodes = [0]
        segments = []
        position = 0
        while position < len(route):
            j = route[position]
            if j in drones:
                following = route[position + 1] if position + 1 < len(route) else None
                if j in sites:
                    target = sites[j]
                    step = 1
                elif following is not None and following not in drones:
                    target = following
                    step = 2
                elif following is None:
                    target = 0
                    step = 1
                else:
                    target = self.nearest_sites(nodes[-1], j)[0] if self.problem.flex else 0
                    step = 1
                segments.append({"type": "drone", "from": nodes[-1], "to": target,
                                 "drone_customer": j, "charge_fraction": 0.0})
                nodes.append(target)
                position += step
            else:
                segments.append({"type": "truck", "from": nodes[-1], "to": j})
                nodes.append(j)
                position += 1
        if nodes[-1] != 0:
            segments.append({"type": "truck", "from": nodes[-1], "to": 0})
            nodes.append(0)
        else:
            # The last move already ends at the depot (a drone landing there).
            pass
        return {"pair_id": pair_id, "truck_route": nodes, "segments": segments}

    def route_eval(self, pair_id, route, drones, sites):
        """(battery shortfall, tardiness, end time, energy) of one route, by the simulator."""
        result = self.problem.simulate([self.build(pair_id, route, drones, sites)], schedule=True)
        low = self.problem.p["battery_min"]
        short = 0.0
        for segment in result.solution["routes"][0]["segments"]:
            short += max(0.0, low - segment["battery_after"])
        s = result.solution
        return short, s["tardiness"], s["makespan"], s["energy"]

    def plan_route(self, pair_id, route, makespan_cap):
        problem = self.problem
        drones = set()
        sites = {}
        # Drone-only customers first: they have no other choice. Following the
        # sortie insertion of Murray & Chu (2015), each one is placed on the gap
        # (launch stop, recovery stop) of its route, among the GAPS_TRIED gaps
        # with the least detour, landing at the recovery stop or at a nearby
        # flexible site, whichever gives the least (battery shortfall,
        # tardiness, energy).
        sequence = []
        for j in route:
            if j not in problem.forced:
                sequence.append(j)
        for j in route:
            if j not in problem.forced:
                continue
            drones.add(j)
            # Candidate gaps: the GAPS_TRIED with the least detour and the
            # GAPS_TRIED whose launch time is closest to j's ready time.
            starts = self.view.schedule(sequence)
            by_detour = []
            by_time = []
            for position in range(len(sequence) + 1):
                if position > 0 and sequence[position - 1] in drones:
                    continue
                if position < len(sequence) and sequence[position] in drones:
                    continue
                before = sequence[position - 1] if position > 0 else 0
                after = sequence[position] if position < len(sequence) else 0
                by_detour.append((problem.dist[before, j] + problem.dist[j, after], position))
                if position > 0:
                    launch = starts[position - 1] + problem.customers[before]["service_time"]
                else:
                    launch = 0.0
                by_time.append((abs(launch - problem.customers[j]["ready_time"]), position))
            by_detour.sort()
            by_time.sort()
            # The gap where the routing put j (between its route neighbours) is
            # always a candidate too.
            earlier = set(route[:route.index(j)])
            own = 0
            for k in range(len(sequence)):
                if sequence[k] in earlier:
                    own = k + 1
            positions = []
            for value, position in [(0.0, own)] + by_detour[:GAPS_TRIED] + by_time[:GAPS_TRIED]:
                if position not in positions:
                    positions.append(position)
            best = None
            for position in positions:
                trial_sequence = sequence[:position] + [j] + sequence[position:]
                source = trial_sequence[position - 1] if position > 0 else 0
                options = [None]
                for f in self.nearest_sites(source, j)[:SITES_TRIED]:
                    options.append(f)
                for f in options:
                    trial_sites = dict(sites)
                    if f is not None:
                        trial_sites[j] = f
                    trial = self.route_eval(pair_id, trial_sequence, drones, trial_sites)
                    key = (round(trial[0], 9), trial[1], trial[3])
                    if best is None or key < best[0]:
                        best = (key, trial_sequence, trial_sites)
            if best is None:               # no free gap: put it first
                sequence = [j] + sequence
            else:
                sequence = best[1]
                sites = best[2]
        route = sequence
        short, late, end, energy = self.route_eval(pair_id, route, drones, sites)

        # Savings rule: candidates in order of the truck distance they save.
        candidates = []
        for position in range(len(route)):
            j = route[position]
            if j not in problem.eligible or j in drones:
                continue
            before = route[position - 1] if position > 0 else 0
            after = route[position + 1] if position + 1 < len(route) else 0
            saving = problem.dist[before, j] + problem.dist[j, after] - problem.dist[before, after]
            candidates.append((saving, j))
        candidates.sort(reverse=True)
        for saving, j in candidates:
            position = route.index(j)
            if position > 0 and route[position - 1] in drones:
                continue
            if position + 1 < len(route) and route[position + 1] in drones:
                continue
            drones.add(j)
            trial_short, trial_late, trial_end, trial_energy = self.route_eval(pair_id, route, drones, sites)
            if (trial_short <= short + 1e-9 and trial_energy < energy - 1e-9 and trial_late <= late + 1e-9
                    and trial_end <= max(end, makespan_cap) + 1e-9):
                short, late, end, energy = trial_short, trial_late, trial_end, trial_energy
            else:
                drones.remove(j)
        return self.build(pair_id, route, drones, sites)

    def decode(self, routes):
        makespan_cap = 0.0
        for route in routes:
            makespan_cap = max(makespan_cap, self.view.route_info(route)[2])
        built = []
        for k in range(len(routes)):
            built.append(self.plan_route(k + 1, routes[k], makespan_cap))
        return self.problem.simulate(built, schedule=True)


# ----------------------------------------------------------------- main loop --

def optimize(problem, algorithm="NSGA-II+", population_size=100, time_limit=60.0, seed=1):
    base = algorithm.rstrip("+")
    if base not in ("NSGA-II", "NSGA-III", "MOEA/D"):
        raise ValueError("Unknown algorithm")
    started = time.perf_counter()
    rng = random.Random(seed)
    view = TruckView(problem)
    decoder = DroneDecoder(problem, view)
    archive = []
    counters = {"evaluations": 0, "best": None}

    def remaining():
        return time.perf_counter() - started < time_limit

    def evaluate(routes):
        individual = Individual(routes, decoder.decode(routes))
        counters["evaluations"] += 1
        best = counters["best"]
        if best is None or individual.cv < best.cv:
            counters["best"] = individual
        if individual.cv == 0:
            for a in archive:
                if a.f == individual.f or dominates(a, individual):
                    return individual
            kept = []
            for a in archive:
                if not dominates(individual, a):
                    kept.append(a)
            kept.append(individual)
            archive[:] = kept
        return individual

    def make_child(a, b):
        routes = bcrc(view, a.routes, b.routes, rng)
        if rng.random() < MUTATION_RATE:
            route_reversal(view, routes, rng)
        if rng.random() < LOCAL_SEARCH_RATE:
            local_search(view, routes)
        return evaluate(routes)

    pop = []
    for index in range(population_size):
        if not remaining():
            break
        if index % 4 == 0:
            routes = solomon_i1(view, rng)
        else:
            routes = random_insertion(view, rng)
        pop.append(evaluate(routes))

    generations = 0
    if base == "MOEA/D" and len(pop) > 1:
        refs = directions(len(pop))
        neighbors = []
        for w in refs:
            order = list(range(len(pop)))
            order.sort(key=lambda j: (w[0] - refs[j][0]) ** 2 + (w[1] - refs[j][1]) ** 2)
            neighbors.append(order[:min(MOEAD_NEIGHBOURS, len(pop))])
        ideal = [min(a.f[0] for a in pop), min(a.f[1] for a in pop)]
        while remaining():
            order = list(range(len(pop)))
            rng.shuffle(order)
            for i in order:
                if not remaining():
                    break
                a, b = rng.sample(neighbors[i], 2)
                child = make_child(pop[a], pop[b])
                ideal = [min(ideal[0], child.f[0]), min(ideal[1], child.f[1])]
                replaced = 0
                candidates = list(neighbors[i])
                rng.shuffle(candidates)
                for j in candidates:
                    if replaced >= MAX_REPLACE:
                        break

                    def scalar(x):
                        worst = 0.0
                        for m in range(2):
                            worst = max(worst, max(refs[j][m], 1e-6) * abs(x.f[m] - ideal[m]))
                        return worst
                    if child.cv < pop[j].cv or (child.cv == pop[j].cv and scalar(child) <= scalar(pop[j])):
                        pop[j] = child
                        replaced += 1
            generations += 1
    elif base != "MOEA/D":
        while remaining():
            ranks = {}
            distances = {}
            fronts = nondominated_sort(pop)
            for rank in range(len(fronts)):
                for i in fronts[rank]:
                    ranks[i] = rank
                distances.update(crowding(pop, fronts[rank]))

            def tournament():
                a = rng.randrange(len(pop))
                b = rng.randrange(len(pop))
                ka = (ranks[a], -distances[a] if base == "NSGA-II" else 0)
                kb = (ranks[b], -distances[b] if base == "NSGA-II" else 0)
                if ka < kb or (ka == kb and rng.random() < 0.5):
                    return pop[a]
                return pop[b]
            offspring = []
            while len(offspring) < population_size and remaining():
                offspring.append(make_child(tournament(), tournament()))
            pop = survival(pop + offspring, len(pop), base, rng)
            generations += 1

    front = []
    archive.sort(key=lambda a: a.f)
    for k in range(len(archive)):
        entry = {"id": k + 1}
        entry.update(archive[k].evaluation.solution)
        front.append(entry)
    result = {"status": "ok" if front else "no_feasible_solution", "pareto_front": front,
              "n_evaluations": counters["evaluations"], "generations": generations,
              "runtime_seconds": time.perf_counter() - started}
    best = counters["best"]
    if not front and best is not None:
        result["best_constraint_violation"] = best.cv
        result["diagnostics"] = best.evaluation.errors
    return result
