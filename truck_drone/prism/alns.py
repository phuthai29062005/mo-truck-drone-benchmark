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

def tw_insert(problem, routes, removed, weight):
    
    for i in removed:
        demand = problem.customers[i]["demand"]
        best_route = None
        best_position = None
        best_cost = None
        for r in range(len(routes)):
            over = max(0.0, route_load(problem, routes[r]) + demand - problem.capacity)
            before = route_tardiness(problem, routes[r])
            for p in range(len(routes[r]) + 1):
                new_route = routes[r][:p] + [i] + routes[r][p:]
                late = route_tardiness(problem, new_route) - before
                cost = insert_cost(routes[r], p, i, problem.dist) + weight * late + 1000 * over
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