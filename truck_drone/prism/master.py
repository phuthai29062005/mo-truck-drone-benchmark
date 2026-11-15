import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

class RoutePool:
    
    def __init__(self, problem, decoder, dp=None):
        
        self.problem = problem
        self.decoder = decoder
        self.routes = {}
        # With a RouteDP, every plan on a route's DP front is its own column.
        self.dp = dp
        
    def add_route(self, route):
        key = tuple(route)
        if key in self.routes:
            return
        
        load = 0.0
        for i in route:
            load += self.problem.customers[i]["demand"]
        
        if load > self.problem.capacity:
            self.routes[key] = None
            return
        
        if self.dp is not None:
            front = self.dp.front(route)
            self.routes[key] = front if front else None
            return

        built = self.decoder.build_route(1, route)
        result = self.problem.simulate([built], schedule=True)
        for error in result.errors:
            if error.startswith("Battery"):
                self.routes[key] = None
                return

        solution = result.solution
        self.routes[key] = (solution["makespan"], solution["energy"], solution["tardiness"])

    def add(self, individual):
        if not individual.is_feasible():
            return
        for route in individual.routes:
            if len(route) > 0:
                self.add_route(route)
                
    def columns(self, tau):
        """(route, plan or None, makespan, energy, tardiness) with makespan <= tau."""
        found = []
        for key, info in self.routes.items():
            if info is None:
                continue
            if self.dp is None:
                if info[0] <= tau:
                    found.append((key, None, info[0], info[1], info[2]))
            else:
                for T, E, L, plan in info:
                    if T <= tau:
                        found.append((key, plan, T, E, L))
        return found

    def solve(self, ids, tau, time_limit=2.0):
        """Routes of the min-energy cover; with a DP, (route, plan) pairs instead."""
        columns = self.columns(tau)
        keys = [c[0] for c in columns]
        if len(keys) == 0:
            return None

        row = {}
        for n in range(len(ids)):
            row[ids[n]] = n

        cover = np.zeros((len(ids), len(keys)))
        energy = np.zeros(len(keys))
        late = np.zeros(len(keys))
        for j in range(len(keys)):
            for i in keys[j]:
                cover[row[i], j] = 1
            energy[j] = columns[j][3]
            late[j] = columns[j][4]

        constraints = [
            LinearConstraint(cover, 1, 1),
            LinearConstraint(np.ones((1, len(keys))), 0, self.problem.n_pairs),
            LinearConstraint(late.reshape(1, -1), 0, self.problem.eps_L),
        ]
        result = milp(energy, constraints=constraints, integrality=np.ones(len(keys)),
                        bounds=Bounds(0, 1), options={"time_limit": time_limit})
        if result.x is None:
            return None

        routes = []
        for j in range(len(keys)):
            if result.x[j] > 0.5:
                if self.dp is None:
                    routes.append(list(keys[j]))
                else:
                    routes.append((list(keys[j]), columns[j][1]))
        return routes