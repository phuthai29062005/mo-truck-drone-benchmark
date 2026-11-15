"""Turn a giant tour into truck-drone routes and evaluate them."""

from .individual import Individual


class Decoder:
    def __init__(self, problem, jump=False):
        self.problem = problem
        # jump=True: a forced customer out of reach from the truck's stop may be
        # served after the truck first drives to a flexible site near it.
        self.jump = jump

    def split(self, tour):
        blocks = []
        current = []
        load = 0

        for i in tour:
            demand = self.problem.customers[i]["demand"]
            if load + demand > self.problem.capacity:
                blocks.append(current)
                current = []
                load = 0
            current.append(i)
            load += demand

        blocks.append(current)
        return blocks

    def nearest_flex(self, source, customer):
        best = None
        best_cost = None
        for site in self.problem.flex:
            cost = self.problem.dist[source, site] + self.problem.dist[customer, site]
            if best_cost is None or cost < best_cost:
                best = site
                best_cost = cost
        return best

    def can_fly(self, source, customer, target):
        late_departure = 1000000000
        energy = self.problem.flight(source, customer, target, late_departure)[0]
        usable = self.problem.p["battery_max"] - self.problem.p["battery_min"]
        if energy <= usable:
            return True
        return False

    def next_stop(self, block, position):
        # The next customer, if the truck is allowed to stop there.
        if position + 1 >= len(block):
            return None
        following = block[position + 1]
        if following in self.problem.forced:
            return None
        return following

    def choose_target(self, source, i, following):
        # Where the drone lands after serving i. None means the truck visits i.
        return self.choose_plan(source, i, following)[1]

    def choose_plan(self, source, i, following):
        """(jump, target): the truck first drives to `jump` (None = launch here);
        target is where the drone lands, None means the truck visits i."""
        if i not in self.problem.eligible:
            return None, None
        if following is not None:
            if self.can_fly(source, i, following):
                return None, following
        if i not in self.problem.forced:
            return None, None

        if not self.jump:
            # Original rule: nearest site by detour, else the following customer.
            site = self.nearest_flex(source, i)
            if self.can_fly(source, i, site):
                return None, site
            if following is not None:
                return None, following
            return None, site

        # A forced customer must fly, so look for any place to land.
        for site in self.sites_by_detour(source, i):
            if self.can_fly(source, i, site):
                return None, site
        # Out of reach from here: drive to a site near i first (F jump), launch there.
        for jump in self.sites_by_distance(i):
            if jump == source:
                continue
            if following is not None and self.can_fly(jump, i, following):
                return jump, following
            for site in self.sites_by_detour(jump, i):
                if self.can_fly(jump, i, site):
                    return jump, site
        # Nothing reaches i: keep the old choice, the simulator will penalise it.
        if following is not None:
            return None, following
        return None, self.nearest_flex(source, i)

    def sites_by_detour(self, source, i):
        d = self.problem.dist
        return sorted(self.problem.flex, key=lambda f: d[source, f] + d[i, f])

    def sites_by_distance(self, i):
        if not hasattr(self, "_near"):
            self._near = {}
        if i not in self._near:
            d = self.problem.dist
            self._near[i] = sorted(self.problem.flex, key=lambda f: d[i, f])[:3]
        return self._near[i]

    def build_route(self, pair_id, block):
        nodes = [0]
        segments = []
        position = 0

        while position < len(block):
            i = block[position]
            source = nodes[-1]
            following = self.next_stop(block, position)
            jump, target = self.choose_plan(source, i, following)
            if jump is not None:
                segments.append({"type": "truck", "from": source, "to": jump})
                nodes.append(jump)
                source = jump

            if target is None:
                target = i
                consume = 1
                segment = {"type": "truck", "from": source, "to": target}
            else:
                if target == following:
                    consume = 2
                else:
                    consume = 1
                segment = {"type": "drone", "from": source, "to": target,
                           "drone_customer": i}

            segments.append(segment)
            nodes.append(target)
            position += consume

        segments.append({"type": "truck", "from": nodes[-1], "to": 0})
        nodes.append(0)
        return {"pair_id": pair_id, "truck_route": nodes, "segments": segments}

    def decode(self, tour):
        blocks = self.split(tour)
        return self.evaluate(tour, blocks)
    
    def decode_routes(self, routes):
        blocks = []
        for route in routes:
            if len(route) > 0:
                blocks.append(route)

        tour = []
        for block in blocks:
            for i in block:
                tour.append(i)
        return self.evaluate(tour, blocks)
        
    def evaluate(self, tour, blocks):
        routes = []
        for k in range(len(blocks)):
            routes.append(self.build_route(k + 1, blocks[k]))
        result = self.problem.simulate(routes, schedule=True)
        return Individual(tour, result, blocks)
    
                          


class FrontDecoder(Decoder):
    """Decoder that plans each route with Route DP and combines them with Outer Split.

    `decode_routes` returns one Individual (picked from the combined front), and
    keeps the rest of the combined front in `last_front` so the caller can offer
    those solutions to the archive without re-running the DP.
    """

    def __init__(self, problem, rng, pick="random", n_sites=3, cap=16, outer_cap=64,
                 gate=False, long_route=15, jump=False):
        super().__init__(problem, jump)
        from .route_dp import OuterSplit, RouteDP
        self.dp = RouteDP(problem, n_sites=n_sites, cap=cap)
        # Long routes get a cheaper DP (fewer sites, fewer labels).
        self.dp_long = RouteDP(problem, n_sites=max(1, n_sites - 1), cap=max(4, cap // 2))
        self.long_route = long_route
        # gate=True: decode greedily first and run the DP only if that is feasible.
        self.gate = gate
        self.outer = OuterSplit(problem.eps_L, cap=outer_cap)
        self.rng = rng
        self.pick = pick
        self.last_front = []

    def evaluate(self, tour, blocks):
        if self.gate:
            greedy = super().evaluate(tour, blocks)
            # "battery": also try the DP when the battery is the only problem,
            # since the DP can choose other landings or charge more.
            rescue = (self.gate == "battery" and greedy.result.errors and
                      all(e.startswith("Battery violation") for e in greedy.result.errors))
            if not greedy.is_feasible() and not rescue:
                self.last_front = []
                return greedy
            if rescue:
                child = self.evaluate_dp(tour, blocks, greedy)
                return child if child.is_feasible() else greedy
        return self.evaluate_dp(tour, blocks, None)

    def evaluate_dp(self, tour, blocks, greedy):
        fronts = []
        for block in blocks:
            dp = self.dp_long if len(block) > self.long_route else self.dp
            front = dp.front(block)
            if not front:
                # No battery-feasible plan within eps_L: fall back to the greedy plan
                # so the solution is still evaluated (and penalised) by the simulator.
                fronts = None
                break
            fronts.append(front)
        if fronts is None:
            self.last_front = []
            return greedy if greedy is not None else super().evaluate(tour, blocks)
        combined = self.outer.combine(fronts)
        if self.pick == "random":
            chosen = self.rng.randrange(len(combined))
        elif self.pick == "energy":
            chosen = min(range(len(combined)), key=lambda k: combined[k][1])
        else:
            chosen = min(range(len(combined)), key=lambda k: combined[k][0])
        self.last_front = [(c, fronts, tour, blocks) for k, c in enumerate(combined) if k != chosen]
        return self.build(combined[chosen], fronts, tour, blocks)

    def build(self, combination, fronts, tour, blocks):
        picks = combination[3]
        routes = []
        for k, (front, pick) in enumerate(zip(fronts, picks)):
            nodes, segments = front[pick][3]
            routes.append({"pair_id": k + 1, "truck_route": list(nodes),
                           "segments": [dict(s) for s in segments]})
        result = self.problem.simulate(routes, schedule=True)
        return Individual(tour, result, blocks)

    def extras(self, archive):
        """Individuals of the last combined front that the archive would accept."""
        found = []
        for combination, fronts, tour, blocks in self.last_front:
            T, E = combination[0], combination[1]
            if combination[2] > self.problem.eps_L:
                continue
            if any(m.objectives[0] <= T and m.objectives[1] <= E for m in archive.members):
                continue
            found.append(self.build(combination, fronts, tour, blocks))
        self.last_front = []
        return found
