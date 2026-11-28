"""NSALNS: Non-dominated Sorting Adaptive Large Neighborhood Search.

Re-implementation of the algorithm in
  Y. Peng, C. Zhang, A. Tanksale, D. Z. Yu (2025). Multi-objective optimization
  for time-dependent vehicle routing problem with drones. Expert Systems with
  Applications 291, 128503. doi:10.1016/j.eswa.2025.128503
(Section 4, Algorithm 1), run on this benchmark's model and simulator.

What follows the paper:
- one drone per truck, one customer per sortie, launched at one truck stop
  (or the depot) and recovered at the next one;
- initial solution: K-means into m clusters (m = number of trucks), a share of
  the customers served by drone, drones placed greedily on the nearest gap of
  their route, two drones never on the same gap (paper Figs. 3-4);
- four operator pairs (paper Figs. 5-8), roulette-wheel selection, weights by
  Eq. (25), probabilities by Eq. (26), scores beta = 18, 12, 7, 3;
- acceptance by Eq. (27) with p_omega = 0.15;
- the accepted solutions form the set S, reduced to its non-dominated front.

What had to be adapted, because the paper's model has no time windows, no
battery and no flexible sites:
- truck customers inside a cluster are ordered by due time, not at random
  (a random order is almost never within eps_L);
- every candidate is evaluated by Problem.simulate, the same simulator as all
  other algorithms; infeasible solutions are compared by total violation first
  (constraint domination, as in the baselines);
- the paper repairs every neighbour before acceptance; time windows and
  battery cannot be repaired that way, so a feasible search rejects
  infeasible neighbours, and an infeasible start only descends on violation;
- the initial routes are checked against time windows as well as capacity
  (fix_time), and drones are placed only where battery and time allow;
- only feasible solutions are reported;
- the stop rule is the same wall-clock budget as the other algorithms instead
  of the paper's 2000 iterations;
- flexible sites are not used (the method has no such move).

Values the paper does not give (marked ASSUMED below): the weight update
coefficient xi and the share of customers sent to drones at the start.
"""

import math
import random
import time

# Values from the paper (Section 5.1).
P_OMEGA = 0.15                     # probability of accepting a worse solution
BETA = (18, 12, 7, 3)              # operator scores beta1..beta4
# ASSUMED: the paper only says xi is in (0, 1). 0.1 is the reaction factor of
# Ropke & Pisinger (2006), the ALNS the paper builds on.
XI = 0.1
# ASSUMED: the paper says "a certain proportion" of customers is served by
# drone at the start, without a number.
DRONE_SHARE = 0.3

TRUCK = "T"
DRONE = "D"


# ---------------------------------------------------------------- helpers --

def dominates(a, b):
    """Constraint domination: lower violation first, then Pareto on (f1, f2)."""
    if a.violation != b.violation:
        return a.violation < b.violation
    fa, fb = a.objectives, b.objectives
    return fa[0] <= fb[0] and fa[1] <= fb[1] and (fa[0] < fb[0] or fa[1] < fb[1])


def kmeans(points, k, rng, rounds=30):
    """Plain Lloyd's K-means. points: {id: (x, y)}. Returns k lists of ids."""
    ids = list(points)
    k = min(k, len(ids))
    centers = [points[i] for i in rng.sample(ids, k)]
    groups = []
    for _ in range(rounds):
        groups = [[] for _ in range(k)]
        for i in ids:
            x, y = points[i]
            best = min(range(k), key=lambda c: (x - centers[c][0]) ** 2 + (y - centers[c][1]) ** 2)
            groups[best].append(i)
        new_centers = []
        for c in range(k):
            if groups[c]:
                xs = [points[i][0] for i in groups[c]]
                ys = [points[i][1] for i in groups[c]]
                new_centers.append((sum(xs) / len(xs), sum(ys) / len(ys)))
            else:
                new_centers.append(centers[c])
        if new_centers == centers:
            break
        centers = new_centers
    return groups


class NSALNS:
    """A route is a list of items (kind, customer), kind = "T" or "D".

    Truck items are the truck's stops in order. A drone item sits in the gap
    between two truck stops (or next to the depot): the drone is launched at
    the stop before it and recovered at the stop after it. Two drone items in a
    row would mean two sorties on one gap, which the paper forbids; the
    adjustment step removes that.
    """

    def __init__(self, problem, seed=1, time_limit=60.0, max_iterations=None):
        self.problem = problem
        self.rng = random.Random(seed)
        self.time_limit = time_limit
        self.max_iterations = max_iterations
        self.m = problem.n_pairs
        self.evaluations = 0

    # ------------------------------------------------------------- decode --

    def to_routes(self, solution):
        """Turn item lists into the simulator's route format."""
        routes = []
        for k, items in enumerate(solution):
            if not items:
                continue
            nodes = [0]
            segments = []
            waiting_drone = None
            for kind, c in items:
                if kind == DRONE:
                    waiting_drone = c
                    continue
                segments.append(self.segment(nodes[-1], c, waiting_drone))
                nodes.append(c)
                waiting_drone = None
            segments.append(self.segment(nodes[-1], 0, waiting_drone))
            nodes.append(0)
            routes.append(dict(pair_id=k + 1, truck_route=nodes, segments=segments))
        return routes

    def segment(self, a, b, drone):
        if drone is None:
            return {"type": "truck", "from": a, "to": b}
        return {"type": "drone", "from": a, "to": b, "drone_customer": drone,
                "charge_fraction": 0.0}

    def evaluate(self, solution):
        self.evaluations += 1
        return self.problem.simulate(self.to_routes(solution), schedule=True)

    # -------------------------------------------------- initial solution --

    def gap_cost(self, items, position, c):
        """Detour of a drone placed at `position` in the item list."""
        before = 0
        for kind, i in reversed(items[:position]):
            if kind == TRUCK:
                before = i
                break
        after = 0
        for kind, i in items[position:]:
            if kind == TRUCK:
                after = i
                break
        d = self.problem.dist
        return d[before, c] + d[c, after]

    def free_gaps(self, items):
        """Positions where a drone item can go without sharing a gap."""
        gaps = []
        for p in range(len(items) + 1):
            left = items[p - 1][0] if p > 0 else TRUCK
            right = items[p][0] if p < len(items) else TRUCK
            if left == TRUCK and right == TRUCK:
                gaps.append(p)
        return gaps

    def initial(self):
        p = self.problem
        rng = self.rng
        # Step 1a: a share of the customers is served by drone.
        drones = set(p.forced)
        for c in p.ids:
            if c in p.eligible and c not in drones and rng.random() < DRONE_SHARE:
                drones.add(c)
        # Step 1b: K-means into m clusters, one route per cluster.
        points = {c: (p.customers[c]["x"], p.customers[c]["y"]) for c in p.ids}
        clusters = kmeans(points, self.m, rng)
        clusters += [[] for _ in range(self.m - len(clusters))]
        self.fix_capacity(clusters)
        solution = []
        for group in clusters:
            trucks = [c for c in group if c not in p.forced]
            # ADAPTED: due-time order instead of the paper's random order.
            trucks.sort(key=lambda c: p.customers[c]["due_time"])
            solution.append([(TRUCK, c) for c in trucks])
        # Step 1c: "the validity of these routes is sequentially verified by
        # constraints" -- the paper checks capacity; here time windows too.
        self.fix_time(solution)
        # Step 2: greedy launch / landing stop for every drone customer.
        # Forced (drone-only) customers first, they have no other choice.
        for k, group in enumerate(clusters):
            for c in sorted(group, key=lambda c: p.customers[c]["due_time"]):
                if c in p.forced:
                    self.place_drone(solution, k, c)
        if p.forced:
            self.fix_time(solution)
        for c in sorted(drones - p.forced, key=lambda c: p.customers[c]["due_time"]):
            k = next(r for r, items in enumerate(solution) if (TRUCK, c) in items)
            self.try_drone(solution, k, c)
        return self.adjust(solution)

    def route_load(self, items):
        return sum(self.problem.customers[c]["demand"] for _, c in items)

    def fix_time(self, solution):
        """ADAPTED (time windows). The paper verifies each route against the
        constraints and adds sub-routes when one fails; its only constraint
        there is capacity. Here a late route gives up one truck customer at a
        time: the one whose move to another (route, position) lowers the total
        tardiness most without adding battery shortfall or overload. Stops when
        no route is late or no move helps.
        """
        p = self.problem
        state = [self.route_check(items) for items in solution]
        for _ in range(4 * len(p.ids)):
            late_routes = [k for k in range(len(solution)) if state[k][0] > 1e-9]
            if not late_routes:
                return
            best = None
            for k in late_routes:
                for q, (kind, c) in enumerate(solution[k]):
                    if kind != TRUCK:
                        continue
                    rest = solution[k][:q] + solution[k][q + 1:]
                    if self.has_double(rest):
                        continue
                    rest_state = self.route_check(rest)
                    if rest_state[1] > state[k][1] + 1e-9:
                        continue
                    gain_k = state[k][0] - rest_state[0]
                    if gain_k <= 1e-9:
                        continue
                    demand = p.customers[c]["demand"]
                    for r, items in enumerate(solution):
                        if r == k or self.route_load(items) + demand > p.capacity:
                            continue
                        spots = [0] + [q2 + 1 for q2, (kd, _) in enumerate(items) if kd == TRUCK]
                        for spot in spots:
                            trial = items[:spot] + [(TRUCK, c)] + items[spot:]
                            if self.has_double(trial):
                                continue
                            trial_state = self.route_check(trial)
                            if trial_state[1] > state[r][1] + 1e-9:
                                continue
                            gain = gain_k - (trial_state[0] - state[r][0])
                            if gain > 1e-9 and (best is None or gain > best[0]):
                                best = (gain, k, rest, rest_state, r, trial, trial_state)
            if best is None:
                return
            _, k, rest, rest_state, r, trial, trial_state = best
            solution[k], state[k] = rest, rest_state
            solution[r], state[r] = trial, trial_state

    def has_double(self, items):
        """True if two drone items share a gap."""
        return any(items[p][0] == DRONE and items[p - 1][0] == DRONE for p in range(1, len(items)))

    def route_check(self, items):
        """(tardiness, battery shortfall) of one route on its own."""
        if not items:
            return 0.0, 0.0
        routes = self.to_routes([items])
        result = self.problem.simulate(routes, schedule=True)
        low = self.problem.p["battery_min"]
        short = 0.0
        for seg in result.solution["routes"][0]["segments"]:
            short += max(0.0, low - seg["battery_after"])
        return result.solution["tardiness"], short

    def try_drone(self, solution, k, c):
        """Turn truck customer c of route k into a drone customer.

        ADAPTED: the paper takes the nearest launch and landing stops, because
        its drones always have enough battery and there are no time windows.
        Here a gap is taken only if the sortie fits the battery and the route's
        tardiness does not grow; the nearest such gap is used. If no gap of the
        route qualifies, the customer stays on the truck.
        """
        items = solution[k]
        old = items.index((TRUCK, c))
        before, _ = self.route_check(items)
        items.pop(old)
        gaps = sorted(self.free_gaps(items), key=lambda g: self.gap_cost(items, g, c))
        for g in gaps:
            items.insert(g, (DRONE, c))
            tardiness, short = self.route_check(items)
            if short <= 1e-9 and tardiness <= before + 1e-9 and not self.has_double(items):
                return True
            items.pop(g)
        items.insert(old, (TRUCK, c))
        return False

    def fix_capacity(self, clusters):
        """Move far customers out of overloaded clusters ("sub-routes are added")."""
        p = self.problem
        load = [sum(p.customers[c]["demand"] for c in g) for g in clusters]
        for k, group in enumerate(clusters):
            while load[k] > p.capacity and group:
                cx = sum(p.customers[c]["x"] for c in group) / len(group)
                cy = sum(p.customers[c]["y"] for c in group) / len(group)
                far = max(group, key=lambda c: (p.customers[c]["x"] - cx) ** 2 + (p.customers[c]["y"] - cy) ** 2)
                demand = p.customers[far]["demand"]
                others = [j for j in range(len(clusters)) if j != k and load[j] + demand <= p.capacity]
                if not others:
                    break
                target = min(others, key=lambda j: min([p.dist[far, c] for c in clusters[j]] or [p.dist[far, 0]]))
                group.remove(far)
                clusters[target].append(far)
                load[k] -= demand
                load[target] += demand

    def place_drone(self, solution, k, c):
        """Put drone-only customer c into the plan.

        Paper Fig. 3, step 2: take the nearest truck stop as launch point and
        the nearest other stop as landing point, and move them next to each
        other. Existing free gaps are also candidates.
        ADAPTED: the launch and landing stops may come from different routes
        (the landing stop then moves into the launch stop's route), and
        candidates are ranked by (added battery shortfall, added tardiness,
        detour) instead of detour alone, because here battery and time windows
        can fail.
        """
        d = self.problem.dist
        where = {}
        for r, items in enumerate(solution):
            for kind, j in items:
                if kind == TRUCK:
                    where[j] = r
        state = {r: self.route_check(items) for r, items in enumerate(solution)}

        moves = []                                  # (detour, {route: new items})
        for r, items in enumerate(solution):
            for g in self.free_gaps(items):
                moves.append((self.gap_cost(items, g, c), {r: items[:g] + [(DRONE, c)] + items[g:]}))
        nearest = sorted(where, key=lambda j: d[j, c])[:6]
        for a in nearest:
            for b in [j for j in nearest if j != a][:3]:
                ra, rb = where[a], where[b]
                change = {}
                if rb != ra:
                    change[rb] = [item for item in solution[rb] if item != (TRUCK, b)]
                base = [item for item in solution[ra] if item != (TRUCK, b)]
                q = base.index((TRUCK, a)) + 1
                change[ra] = base[:q] + [(DRONE, c), (TRUCK, b)] + base[q:]
                moves.append((d[a, c] + d[c, b], change))

        best = None
        for detour, change in moves:
            if any(self.has_double(items) for items in change.values()):
                continue
            if any(self.route_load(items) > self.problem.capacity for items in change.values()):
                continue
            short = late = 0.0
            for r, items in change.items():
                new_late, new_short = self.route_check(items)
                late += max(0.0, new_late - state[r][0])
                short += max(0.0, new_short - state[r][1])
            key = (short, late, detour)
            if best is None or key < best[0]:
                best = (key, change)
        if best is None:                            # always possible: an empty gap somewhere
            r = min(range(len(solution)), key=lambda r: len(solution[r]))
            solution[r].insert(0, (DRONE, c))
            self.adjust(solution)
            return
        for r, items in best[1].items():
            solution[r] = items

    def adjust(self, solution):
        """Paper Fig. 4: two drones on one gap -> move one of them."""
        for k in range(len(solution)):
            p = 1
            while p < len(solution[k]):
                if solution[k][p][0] == DRONE and solution[k][p - 1][0] == DRONE:
                    kind, c = solution[k].pop(p if self.rng.random() < 0.5 else p - 1)
                    gaps = self.free_gaps(solution[k])
                    if gaps:
                        solution[k].insert(self.rng.choice(gaps), (DRONE, c))
                    else:
                        self.place_drone(solution, k, c)
                    p = 1
                else:
                    p += 1
        return solution

    # ----------------------------------------------------------- operators --

    def op1_relocate(self, solution):
        """Fig. 5: remove one customer of a route, reinsert it anywhere in the same route."""
        routes = [k for k, items in enumerate(solution) if len(items) >= 2]
        if not routes:
            return None
        k = self.rng.choice(routes)
        items = solution[k]
        old = self.rng.randrange(len(items))
        item = items.pop(old)
        if item[0] == DRONE:
            gaps = self.free_gaps(items)
            items.insert(self.rng.choice(gaps) if gaps else old, item)
        else:
            items.insert(self.rng.randrange(len(items) + 1), item)
        return solution

    def op2_swap(self, solution):
        """Fig. 6: swap two truck customers of one route."""
        routes = [k for k, items in enumerate(solution)
                  if sum(kind == TRUCK for kind, _ in items) >= 2]
        if not routes:
            return None
        items = solution[self.rng.choice(routes)]
        trucks = [p for p, (kind, _) in enumerate(items) if kind == TRUCK]
        a, b = self.rng.sample(trucks, 2)
        items[a], items[b] = items[b], items[a]
        return solution

    def op3_move_sortie(self, solution):
        """Fig. 7: move a (launch stop, drone customer, landing stop) block inside its route."""
        blocks = []
        for k, items in enumerate(solution):
            for p in range(1, len(items) - 1):
                if items[p][0] == DRONE and items[p - 1][0] == TRUCK and items[p + 1][0] == TRUCK:
                    blocks.append((k, p))
        if not blocks:
            return None
        k, p = self.rng.choice(blocks)
        items = solution[k]
        block = items[p - 1:p + 2]
        del items[p - 1:p + 2]
        # Insert after a truck customer (or at the start of the route).
        spots = [0] + [q + 1 for q, (kind, _) in enumerate(items) if kind == TRUCK]
        q = self.rng.choice(spots)
        items[q:q] = block
        return solution

    def op4_balance(self, solution):
        """Fig. 8: move truck customers from the largest route to nearby truck
        customers of routes with fewer customers."""
        sizes = [len(items) for items in solution]
        big = max(range(len(solution)), key=lambda k: sizes[k])
        small = min(sizes)
        moves = max(1, (sizes[big] - small) // 2)
        d = self.problem.dist
        moved = False
        for _ in range(moves):
            trucks = [p for p, (kind, _) in enumerate(solution[big]) if kind == TRUCK]
            if not trucks:
                break
            kind, c = solution[big].pop(self.rng.choice(trucks))
            best_route, best_pos, best_dist = None, None, math.inf
            for r, items in enumerate(solution):
                if r == big or len(items) >= len(solution[big]):
                    continue
                if not any(kd == TRUCK for kd, _ in items):
                    if d[c, 0] < best_dist:
                        best_route, best_pos, best_dist = r, len(items), d[c, 0]
                for q, (kd, j) in enumerate(items):
                    if kd == TRUCK and d[c, j] < best_dist:
                        best_route, best_pos, best_dist = r, q + 1, d[c, j]
            if best_route is None:
                solution[big].append((TRUCK, c))
                break
            solution[best_route].insert(best_pos, (TRUCK, c))
            moved = True
        return solution if moved else None

    # ---------------------------------------------------------- main loop --

    def run(self):
        p = self.problem
        started = time.perf_counter()
        rng = self.rng
        operators = [self.op1_relocate, self.op2_swap, self.op3_move_sortie, self.op4_balance]
        weights = [1.0] * 4
        scores = [0.0] * 4          # rho_n, summed over the run
        uses = [0] * 4              # T_n

        current = self.initial()
        current_eval = self.evaluate(current)
        best = current_eval         # x_g, the current non-dominated reference
        archive = []                # feasible part of S, kept non-dominated
        self.add(archive, current_eval)
        iterations = 0

        def time_left():
            if self.max_iterations is not None and iterations >= self.max_iterations:
                return False
            return time.perf_counter() - started < self.time_limit

        while time_left():
            iterations += 1
            # Roulette wheel, Eq. (26).
            total = sum(weights)
            pick, acc = rng.random() * total, 0.0
            n = 3
            for i, w in enumerate(weights):
                acc += w
                if pick <= acc:
                    n = i
                    break
            candidate = operators[n]([list(items) for items in current])
            if candidate is None:
                continue
            candidate = self.adjust(candidate)
            new_eval = self.evaluate(candidate)
            uses[n] += 1

            # ADAPTED: the paper sends every neighbour through a feasibility
            # check and repairs it before acceptance ("Solutions obtained by
            # the neighborhood operations must undergo a feasibility check").
            # Time windows and battery cannot be repaired that way, so once
            # the search is feasible an infeasible neighbour is rejected.
            if new_eval.violation > 0 and current_eval.violation == 0:
                scores[n] += BETA[3]
            elif self.better_somewhere(new_eval, current_eval):
                # Accepted: new solution becomes current; score against x_g.
                current, current_eval = candidate, new_eval
                self.add(archive, new_eval)
                level = self.compare_to_best(new_eval, best)
                if level == 1:
                    best = new_eval
                scores[n] += BETA[level - 1]
            else:
                scores[n] += BETA[3]
                # Eq. (27), worse solution accepted. While still infeasible the
                # search only descends on the violation.
                if current_eval.violation == 0 and rng.random() < P_OMEGA:
                    current, current_eval = candidate, new_eval
                    self.add(archive, new_eval)

            # Eq. (25), every iteration.
            for i in range(4):
                if uses[i] > 0:
                    weights[i] = (1 - XI) * weights[i] + XI * scores[i] / uses[i]

        runtime = time.perf_counter() - started
        archive.sort(key=lambda e: e.objectives)
        front = [dict(id=k, **e.solution) for k, e in enumerate(archive, 1)]
        result = dict(status="ok" if front else "no_feasible_solution", pareto_front=front,
                      n_evaluations=self.evaluations, iterations=iterations,
                      runtime_seconds=runtime, operator_weights=weights)
        if not front:
            result.update(best_constraint_violation=best.violation, diagnostics=best.errors)
        return result

    def better_somewhere(self, new, old):
        """Eq. (27): accept if some objective is smaller (violation compared first)."""
        if new.violation != old.violation:
            return new.violation < old.violation
        return any(a < b for a, b in zip(new.objectives, old.objectives))

    def compare_to_best(self, new, best):
        """1 = both objectives better than x_g, 2 = one better, 3 = not better."""
        if new.violation != best.violation:
            return 1 if new.violation < best.violation else 3
        better = sum(a < b for a, b in zip(new.objectives, best.objectives))
        return 1 if better == 2 else (2 if better == 1 else 3)

    def add(self, archive, evaluation):
        """Keep the feasible, non-dominated part of the accepted set S."""
        if evaluation.violation > 0:
            return
        for a in archive:
            if a.objectives == evaluation.objectives or dominates(a, evaluation):
                return
        archive[:] = [a for a in archive if not dominates(evaluation, a)] + [evaluation]


def optimize(problem, seed=1, time_limit=60.0, max_iterations=None):
    """Same call shape as the baselines' runner: returns the result dict."""
    errors = problem.preflight()
    if errors:
        return dict(status="infeasible_precheck", diagnostics=errors, pareto_front=[],
                    n_evaluations=0, runtime_seconds=0.0)
    return NSALNS(problem, seed, time_limit, max_iterations).run()
