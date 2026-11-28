"""Moves on a giant tour, and the adaptive choice between them."""

SWAP = 0
TWO_OPT = 1
OR_OPT = 2


def swap(tour, a, b):
    temp = tour[a]
    tour[a] = tour[b]
    tour[b] = temp


def two_opt(tour, a, b):
    if a > b:
        temp = a
        a = b
        b = temp
    while a < b:
        swap(tour, a, b)
        a = a + 1
        b = b - 1


def or_opt(tour, a, b):
    customer = tour.pop(a)
    tour.insert(b, customer)


def mutate_routes(routes, operator, u, v):
    if operator == SWAP:
        swap_customers(routes, u, v)
    elif operator == TWO_OPT:
        two_opt_star(routes, u, v)
    else:
        relocate(routes, u, v)
        
def find(routes, customer):
    for r in range(len(routes)):
        for p in range(len(routes[r])):
            if routes[r][p] == customer:
                return r, p
            
def relocate(routes, u, v):
    ru, pu = find(routes, u)
    routes[ru].pop(pu)
    rv, pv = find(routes, v)
    routes[rv].insert(pv + 1, u)

def swap_customers(routes, u, v):
    ru, pu = find(routes, u)
    rv, pv = find(routes, v)
    routes[ru][pu] = v
    routes[rv][pv] = u
    
def two_opt_star(routes, u, v):
    ru, pu = find(routes, u)
    rv, pv = find(routes, v)

    if ru == rv:
        a = min(pu, pv)
        b = max(pu, pv)
        while a < b:
            temp = routes[ru][a]
            routes[ru][a] = routes[ru][b]
            routes[ru][b] = temp
            a = a + 1
            b = b - 1
    else:
        tail_u = routes[ru][pu + 1:]
        tail_v = routes[rv][pv + 1:]
        routes[ru] = routes[ru][:pu + 1] + tail_v
        routes[rv] = routes[rv][:pv + 1] + tail_u


def crossover(a, b, rng):
    n = len(a)
    left = rng.randrange(n + 1)
    right = rng.randrange(n + 1)
    if left > right:
        temp = left
        left = right
        right = temp

    keep = []
    for p in range(left, right):
        keep.append(a[p])

    used = set()
    for i in keep:
        used.add(i)

    remaining = []
    for i in b:
        if i not in used:
            remaining.append(i)

    child = []
    for p in range(left):
        child.append(remaining[p])
    for i in keep:
        child.append(i)
    for p in range(left, len(remaining)):
        child.append(remaining[p])
    return child


class OperatorSelector:
    def __init__(self, count, decay=0.9999):
        self.scores = []
        for k in range(count):
            self.scores.append(1.0)
        self.decay = decay

    def pick(self, rng):
        total = 0.0
        for score in self.scores:
            total += score
        r = rng.random() * total
        running = 0.0
        for k in range(len(self.scores) - 1):
            running += self.scores[k]
            if r < running:
                return k
        return len(self.scores) - 1

    def update(self, operator, success):
        if success:
            self.scores[operator] += 1.0
        self.scores[operator] *= self.decay


def pick_routes(routes, rng):
    
    count = len(routes) // 2
    if count < 1:
        count = 1
        
    k = rng.randint(1, count)
    
    start = rng.randrange(len(routes))
    chosen = []
    for t in range(k):
        index = (start + t) % len(routes)
        chosen.append(routes[index])
    return chosen

def overlap_routes(chosen, routes_b):
    
    taken = set()
    for route in chosen:
        for i in route:
            taken.add(i)
            
    scores = []
    for route in routes_b:
        score = 0
        for i in route:
            if i in taken:
                score += 1
        scores.append(score)
    
    def key(index):
        return scores[index]
    
    order = list(range(len(routes_b)))
    order.sort(key=key, reverse=True)
    
    picked = []
    for t in range(len(chosen)):
        picked.append(order[t])
    return picked

        
def build_child(chosen, routes_b, picked):
    taken = set()
    for route in chosen:
        for i in route:
            taken.add(i)
            
    child = []
    for index in range(len(routes_b)):
        if index in picked:
            continue
        route = []
       
        for i in routes_b[index]:
            if i not in taken:
                route.append(i)
        if len(route) > 0:
            child.append(route)
            
    for route in chosen:
        child.append(route.copy())
    return child

def insert_missing(child, all_ids, dist):
    present = set()
    for route in child:
        for i in route:
            present.add(i)

    for i in all_ids:
        if i in present:
            continue

        best_route = None
        best_position = None
        best_cost = None
        for r in range(len(child)):
            for p in range(len(child[r])):
                cost = dist[i, child[r][p]]
                if best_cost is None or cost < best_cost:
                    best_route = r
                    best_position = p
                    best_cost = cost

        child[best_route].insert(best_position + 1, i)
        present.add(i)
    return child

def srex(routes_a, routes_b, all_ids, dist, rng):
    chosen = pick_routes(routes_a, rng)
    picked = overlap_routes(chosen, routes_b)
    child = build_child(chosen, routes_b, picked)
    insert_missing(child, all_ids, dist)
    return child