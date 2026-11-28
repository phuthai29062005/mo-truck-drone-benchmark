from .operators import find

def random_removal(routes, q, rng):
    
    customers = []
    for route in routes:
        for i in route:
            customers.append(i)
            
    removed = rng.sample(customers, q)
    
    for i in removed:
        r, p = find(routes, i)
        routes[r].pop(p)
    return removed

def insert_cost(routes, p, i, dist):
    if p  == 0:
        before = 0
    else: 
        before = routes[p - 1]
    if p == len(routes):
        after = 0
    else:
        after = routes[p]
        
    return dist[before, i] + dist[i, after] - dist[before, after]

def greedy_insert(routes, removed, dist):
    for i in removed:
        best_route = None
        best_position = None
        best_cost = None
        for r in range(len(routes)):
            for p in range(len(routes[r]) + 1):
                cost = insert_cost(routes[r], p, i, dist)
                if best_cost is None or cost < best_cost:
                    best_route = r
                    best_position = p
                    best_cost = cost
        routes[best_route].insert(best_position, i)
    return routes

            
def route_tardiness(problem, route):
    factor = problem.p["detour_factor"] / problem.p["truck_speed"]
    clock = 0.0
    total = 0.0
    previous = 0
    for i in route:
        customer = problem.customers[i]
        clock += problem.dist[previous, i] * factor
        start = max(clock, customer["ready_time"])
        total = total + max(0.0, start - customer["due_time"])
        clock = start + customer["service_time"]
        previous = i
    return total

def route_load(problem, route):
    load = 0.0
    for i in route:
        load += problem.customers[i]["demand"]
    return load



def unreachable_count(problem, route):
    """How many forced (drone-only) customers of the route the drone cannot reach.

    Mirrors the greedy decoder: a forced customer is launched from the stop
    before it if that stop is a truck stop (non-forced customer or the depot),
    else from a flexible site (the truck is at a site after a sortie, and may
    first drive to a site near the customer); it lands at the next customer if
    that is a truck stop, else at a site. Energy is checked at its worst case.
    """
    if not problem.forced:
        return 0
    memo = problem.__dict__.setdefault("_reach_memo", {})
    usable = problem.p["battery_max"] - problem.p["battery_min"]
    count = 0
    for p, i in enumerate(route):
        if i not in problem.forced:
            continue
        before = route[p - 1] if p > 0 else 0
        after = route[p + 1] if p + 1 < len(route) else None
        key = (before if before not in problem.forced else None, i,
               after if after is not None and after not in problem.forced else None)
        if key not in memo:
            near = sorted(problem.flex, key=lambda f: problem.dist[i, f])[:3]
            launches = ([key[0]] if key[0] is not None else []) + near
            targets = ([key[2]] if key[2] is not None else []) + near
            memo[key] = any(problem.flight(a, i, b, 1e9)[0] <= usable
                            for a in launches for b in targets)
        if not memo[key]:
            count += 1
    return count


def tw_insert(problem, routes, removed, weight, reach_penalty=0.0):
    """Greedy insertion: distance + weight x truck-only tardiness + 1000 x overload,
    + reach_penalty per forced customer the insertion makes unreachable (0 = off)."""
    
    for i in removed:
        demand = problem.customers[i]["demand"]
        best_route = None
        best_position = None
        best_cost = None
        for r in range(len(routes)):
            over = max(0.0, route_load(problem, routes[r]) + demand - problem.capacity)
            before = route_tardiness(problem, routes[r])
            lost = unreachable_count(problem, routes[r]) if reach_penalty else 0
            for p in range(len(routes[r]) + 1):
                new_route = routes[r][:p] + [i] + routes[r][p:]
                late = route_tardiness(problem, new_route) - before
                cost = insert_cost(routes[r], p, i, problem.dist) + weight * late + 1000 * over
                if reach_penalty and problem.forced:
                    cost += reach_penalty * (unreachable_count(problem, new_route) - lost)
                if best_cost is None or cost < best_cost:
                    best_route = r
                    best_position = p
                    best_cost = cost
        routes[best_route].insert(best_position, i)
    return routes

def related_removal(problem, routes, q, rng):
    customers = []
    for route in routes:
        for i in route:
            customers.append(i)
            
    seed = rng.choice(customers)
    far = 0.0
    for i in customers:
        if problem.dist[seed, i] > far:
            far = problem.dist[seed, i]
    due = problem.customers[seed]["due_time"]
    horizon = problem.instance["horizon"]

    def score(i):
        gap = abs(problem.customers[i]["due_time"] - due)
        return problem.dist[seed, i] / far + gap / horizon
    
    customers.sort(key=score)
    removed = customers[:q]
    for i in removed:
        r, p = find(routes, i)
        routes[r].pop(p)
    
    return removed

def route_end(problem, route):
    """Truck-only return time to the depot (waiting for ready times included)."""
    factor = problem.p["detour_factor"] / problem.p["truck_speed"]
    clock = 0.0
    previous = 0
    for i in route:
        customer = problem.customers[i]
        clock += problem.dist[previous, i] * factor
        clock = max(clock, customer["ready_time"]) + customer["service_time"]
        previous = i
    return clock + problem.dist[previous, 0] * factor


def minmax_insert(problem, routes, removed, weight, reach_penalty=0.0, span_weight=100.0):
    """Like tw_insert, plus span_weight x (how far the route's truck-only end time
    goes past the latest end time of the other routes). Empty routes are used
    when that is cheaper, so customers spread over more trucks (lower makespan)."""
    for i in removed:
        demand = problem.customers[i]["demand"]
        ends = [route_end(problem, route) if route else 0.0 for route in routes]
        best = None
        for r in range(len(routes)):
            others = max([e for k, e in enumerate(ends) if k != r], default=0.0)
            over = max(0.0, route_load(problem, routes[r]) + demand - problem.capacity)
            before = route_tardiness(problem, routes[r])
            lost = unreachable_count(problem, routes[r]) if reach_penalty else 0
            for p in range(len(routes[r]) + 1):
                new_route = routes[r][:p] + [i] + routes[r][p:]
                late = route_tardiness(problem, new_route) - before
                span = max(0.0, route_end(problem, new_route) - others)
                cost = (insert_cost(routes[r], p, i, problem.dist) + weight * late
                        + 1000 * over + span_weight * span)
                if reach_penalty and problem.forced:
                    cost += reach_penalty * (unreachable_count(problem, new_route) - lost)
                if best is None or cost < best[0]:
                    best = (cost, r, p)
        routes[best[1]].insert(best[2], i)
    return routes
