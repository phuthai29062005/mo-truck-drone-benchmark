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

    def build_route(self, pair_id, block):
        nodes = [0]
        segments = []
        position = 0

        while position < len(block):
            i = block[position]

            if i in self.problem.eligible:
                if position + 1 < len(block) and block[position + 1] not in self.problem.forced:
                    target = block[position + 1]
                    consume = 2
                else:
                    target = self.nearest_flex(nodes[-1], i)
                    consume = 1
                segment = {"type": "drone", "from": nodes[-1], "to": target,
                           "drone_customer": i}
            else:
                target = i
                consume = 1
                segment = {"type": "truck", "from": nodes[-1], "to": target}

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
    
                          
