"""Turn a giant tour into truck-drone routes and evaluate them."""

from .individual import Individual


class Decoder:
    def __init__(self, problem):
        self.problem = problem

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
        if i not in self.problem.eligible:
            return None
        if following is not None:
            if self.can_fly(source, i, following):
                return following
        if i not in self.problem.forced:
            return None

        # A forced customer must fly, so look for any place to land.
        site = self.nearest_flex(source, i)
        if self.can_fly(source, i, site):
            return site
        if following is not None:
            return following
        return site

    def build_route(self, pair_id, block):
        nodes = [0]
        segments = []
        position = 0

        while position < len(block):
            i = block[position]
            source = nodes[-1]
            following = self.next_stop(block, position)
            target = self.choose_target(source, i, following)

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
    
                          
