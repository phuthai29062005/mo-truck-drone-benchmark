"""Epsilon-constrained set-partitioning master over routes found during the search.

Columns are the routes of archive entrants, costed by their greedy plan:
min total energy s.t. every customer exactly once, at most n_pairs routes,
total tardiness <= eps_L, and only routes whose own duration is <= tau.
"""
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

class RoutePool:
    
    def __init__(self, problem, decoder):
        
        self.problem = problem
        self.decoder = decoder
        self.routes = {}
        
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
                
    def solve(self, ids, tau, time_limit=2.0):
        keys = []
        for key in self.routes:
            info = self.routes[key]
            if info is not None and info[0] <= tau:
                keys.append(key)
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
            energy[j] = self.routes[keys[j]][1]
            late[j] = self.routes[keys[j]][2]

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
                routes.append(list(keys[j]))
        return routes