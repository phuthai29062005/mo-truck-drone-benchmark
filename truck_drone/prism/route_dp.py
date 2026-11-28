"""Route DP: all good truck/drone plans for one ordered block of customers.

A label is the state of the truck-drone pair after it has finished at a stop:
the time it is ready to leave, the drone battery, the energy used so far, and
the tardiness so far. Labels at the same stop are compared by dominance
(earlier, more battery, less energy, less tardiness). Transitions follow the
simulator exactly (same charging rule, same formulas), so the objective values
of a reconstructed plan equal `Problem.simulate(..., schedule=True)`.

Moves from a label at stop v, before customer j = block[p]:
  T    the truck drives to j and serves it;
  D    the drone serves j. The truck may first drive to a nearby flexible site
       to launch from there (the F jump), and the drone lands either at the
       next customer of the block, which the truck then serves (D-C), or at a
       nearby flexible site or the depot (D-F).

`OuterSplit` combines the per-route fronts into fronts of whole solutions:
makespan is the max over routes, energy and tardiness add up, and total
tardiness must stay within eps_L.
"""

TOL = 1e-7
BISECTION_STEPS = 45          # the simulator's charge-time bisection


class Label:
    __slots__ = ("clock", "battery", "energy", "late", "parent", "segments", "node")

    def __init__(self, clock, battery, energy, late, parent, segments, node):
        self.clock = clock          # ready to leave `node`
        self.battery = battery
        self.energy = energy        # truck energy + drone energy / eta
        self.late = late
        self.parent = parent
        self.segments = segments    # segments added by the move that made this label
        self.node = node

    def dominates(self, other):
        return (self.clock <= other.clock + TOL and self.battery >= other.battery - TOL
                and self.energy <= other.energy + TOL and self.late <= other.late + TOL)


def insert_label(bucket, label):
    """Add `label` to a list of mutually non-dominated labels. True if kept."""
    for other in bucket:
        if other.dominates(label):
            return False
    bucket[:] = [other for other in bucket if not label.dominates(other)]
    bucket.append(label)
    return True


def thin(bucket, size, eps_L):
    """Keep at most `size` labels: one per epsilon box, then an even spread.

    The label with least tardiness and the one with most battery are always kept.
    """
    if len(bucket) <= size:
        return bucket
    boxes = {}
    step_late = max(0.01 * eps_L, 1e-9)
    for label in bucket:
        key = (round(label.clock / 0.5), round(label.battery / 0.01), round(label.late / step_late))
        if key not in boxes or label.energy < boxes[key].energy:
            boxes[key] = label
    kept = list(boxes.values())
    if len(kept) <= size:
        return kept
    must = {id(min(kept, key=lambda x: x.late)): min(kept, key=lambda x: x.late),
            id(max(kept, key=lambda x: x.battery)): max(kept, key=lambda x: x.battery)}
    rest = sorted((x for x in kept if id(x) not in must), key=lambda x: x.clock)
    room = size - len(must)
    if room > 0 and rest:
        picks = [rest[round(k * (len(rest) - 1) / max(1, room - 1))] for k in range(room)]
    else:
        picks = []
    chosen = dict(must)
    for label in picks:
        chosen[id(label)] = label
    return list(chosen.values())


class RouteDP:
    def __init__(self, problem, n_sites=3, cap=16, cache_size=200000):
        self.problem = problem
        self.p = problem.p
        self.n_sites = n_sites
        self.cap = cap
        self.cache = {}
        self.cache_size = cache_size
        self.site_cache = {}
        self.truck_factor = self.p["detour_factor"] / self.p["truck_speed"]
        self.energy_rate = self.p.get("truck_energy_rate", 1.0)

    # ---- moves, written to match Problem.simulate(schedule=True) ----

    def drive(self, label, target):
        """Truck segment label.node -> target (the drone rides and charges)."""
        p, problem = self.p, self.problem
        duration = problem.dist[label.node, target] * self.truck_factor
        charge = min(p["battery_max"] - label.battery,
                     problem.eta_c * p["charge_rate_moving"] * duration)
        energy = label.energy + problem.dist[label.node, target] * p["detour_factor"] * self.energy_rate
        segment = {"type": "truck", "from": label.node, "to": target}
        return Label(label.clock + duration, label.battery + charge, energy, label.late,
                     label, [segment], target)

    def serve(self, label):
        """The truck serves the customer it stands at (if any)."""
        node = label.node
        if node not in self.problem.customers:
            return label
        c = self.problem.customers[node]
        start = max(label.clock, c["ready_time"])
        late = label.late + c.get("weight", 1.0) * max(0.0, start - c["due_time"])
        label.clock = start + c["service_time"]
        label.late = late
        return label

    def fly(self, label, j, target):
        """Drone segment label.node -> target serving j. None if the battery cannot do it."""
        p, problem = self.p, self.problem
        i = label.node
        battery, depart0 = label.battery, label.clock
        rate = problem.eta_c * p["charge_rate_stopped"]
        e0 = problem.flight(i, j, target, depart0)[0]
        if e0 > p["battery_max"] - p["battery_min"] + TOL:
            return None          # even a full battery is not enough, and later is worse

        def deficit(c_time):
            energy = problem.flight(i, j, target, depart0 + c_time)[0]
            need = min(p["battery_max"], p["battery_min"] + energy)
            q = min(p["battery_max"] - battery, rate * c_time)
            return need - battery - q

        lo, hi = 0.0, (p["battery_max"] - battery) / rate if rate > 0 else 0.0
        if deficit(0) > 0 and hi > 0:
            for _ in range(BISECTION_STEPS):
                mid = (lo + hi) / 2
                if deficit(mid) > 0:
                    lo = mid
                else:
                    hi = mid
            charge_time = hi
        else:
            charge_time = 0.0
        charge = min(p["battery_max"] - battery, rate * charge_time)
        clock = depart0 + charge_time
        e, hover, wait, start, duration = problem.flight(i, j, target, clock)
        after = battery + charge - e
        if after < p["battery_min"] - TOL:
            return None
        c = problem.customers[j]
        late = label.late + c.get("weight", 1.0) * max(0.0, start - c["due_time"])
        energy = (label.energy + problem.dist[i, target] * p["detour_factor"] * self.energy_rate
                  + e / problem.eta_c)
        segment = {"type": "drone", "from": i, "to": target, "drone_customer": j}
        return Label(clock + duration, after, energy, late, label, [segment], target)

    # ---- candidate flexible sites ----

    def sites_near(self, source, j):
        """The n_sites flexible sites with the least dist(source, f) + dist(j, f)."""
        key = (source, j)
        if key not in self.site_cache:
            d = self.problem.dist
            ranked = sorted(self.problem.flex, key=lambda f: d[source, f] + d[j, f])
            self.site_cache[key] = ranked[:self.n_sites]
        return self.site_cache[key]

    # ---- the DP ----

    def front(self, block):
        """Non-dominated (makespan, energy, tardiness, plan) of one route, cached."""
        key = tuple(block)
        if key in self.cache:
            return self.cache[key]
        result = self.solve(block)
        if len(self.cache) >= self.cache_size:
            self.cache.clear()
        self.cache[key] = result
        return result

    def solve(self, block):
        problem, eps = self.problem, self.problem.eps_L
        forced, eligible = problem.forced, problem.eligible
        n = len(block)
        start = Label(0.0, self.p["battery_max"], 0.0, 0.0, None, [], 0)
        states = [dict() for _ in range(n + 1)]   # states[p][node] = labels
        states[0][0] = [start]
        for p in range(n):
            for node in list(states[p]):
                labels = thin(states[p][node], self.cap, eps)
                states[p][node] = labels
                for label in labels:
                    self.expand(block, p, label, states, forced, eligible, eps)
        finals = []
        for node, labels in states[n].items():
            for label in labels:
                home = self.drive(label, 0)
                finals.append(home)
        return self.final_front(finals)

    def push(self, states, p, label, eps):
        if label is None or label.late > eps + TOL:
            return
        bucket = states[p].setdefault(label.node, [])
        insert_label(bucket, label)

    def expand(self, block, p, label, states, forced, eligible, eps):
        j = block[p]
        n = len(block)
        # T: truck serves j.
        if j not in forced:
            self.push(states, p + 1, self.serve(self.drive(label, j)), eps)
        if j not in eligible:
            return
        # Launch points: here, or a nearby flexible site (F jump).
        launches = [label]
        if label.node not in problem_flex(self.problem):
            for f in self.sites_near(label.node, j):
                launches.append(self.drive(label, f))
        following = block[p + 1] if p + 1 < n else None
        for launch in launches:
            # D-C: land at the next customer, which the truck then serves.
            if following is not None and following not in forced:
                landed = self.fly(launch, j, following)
                if landed is not None:
                    self.push(states, p + 2, self.serve(landed), eps)
            # D-F: land at a nearby flexible site (or the depot after the last customer).
            targets = list(self.sites_near(launch.node, j))
            if following is None:
                targets.append(0)
            for target in targets:
                self.push(states, p + 1, self.fly(launch, j, target), eps)

    def final_front(self, finals):
        """Keep plans not dominated in (makespan, energy, tardiness)."""
        kept = []
        for label in sorted(finals, key=lambda x: (x.clock, x.energy, x.late)):
            if any(k.clock <= label.clock + TOL and k.energy <= label.energy + TOL
                   and k.late <= label.late + TOL for k in kept):
                continue
            kept.append(label)
        plans = []
        for label in kept:
            plans.append((label.clock, label.energy, label.late, self.plan(label)))
        return plans

    def plan(self, label):
        segments = []
        while label is not None:
            segments[:0] = label.segments
            label = label.parent
        nodes = [0] + [s["to"] for s in segments]
        return nodes, segments


def problem_flex(problem):
    return problem.flex


class OuterSplit:
    """Combine per-route fronts into whole-solution fronts (max makespan, sum energy)."""

    def __init__(self, eps_L, cap=64):
        self.eps_L = eps_L
        self.cap = cap

    def combine(self, fronts):
        """fronts: one list of (T, E, L, plan) per route. Returns [(T, E, L, [plan index per route])]."""
        labels = [(0.0, 0.0, 0.0, ())]
        for front in fronts:
            merged = []
            for T, E, L, picks in labels:
                for k, (t, e, l, plan) in enumerate(front):
                    late = L + l
                    if late > self.eps_L + TOL:
                        continue
                    merged.append((max(T, t), E + e, late, picks + (k,)))
            if not merged:
                # No combination meets eps_L: keep the least-tardy one so the
                # caller still gets a (penalised) solution.
                best = min(((max(T, t), E + e, L + l, picks + (k,))
                            for T, E, L, picks in labels
                            for k, (t, e, l, plan) in enumerate(front)), key=lambda x: x[2])
                merged = [best]
            labels = self.prune(merged)
        return labels

    def prune(self, merged):
        merged.sort(key=lambda x: (x[0], x[1], x[2]))
        kept = []
        for x in merged:
            if any(k[0] <= x[0] + TOL and k[1] <= x[1] + TOL and k[2] <= x[2] + TOL for k in kept):
                continue
            kept.append(x)
        if len(kept) > self.cap:
            # Keep the extremes and an even spread along makespan.
            step = (len(kept) - 1) / (self.cap - 1)
            kept = [kept[round(k * step)] for k in range(self.cap)]
        return kept
