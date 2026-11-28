import random
from truck_drone.prism.alns import random_removal

rng = random.Random(1)
routes = [[1, 2, 3], [4, 5], [6, 7, 8]]
removed = random_removal(routes, 3, rng)
print("removed:", removed)
print("routes:", routes)

import math
from truck_drone.prism.alns import insert_cost, greedy_insert

place = {0: (0, 0), 1: (10, 0), 2: (10, 2), 3: (10, 4), 4: (0, 10), 5: (2, 10)}
dist = {}
for a in place:
    for b in place:
        dist[a, b] = math.hypot(place[a][0] - place[b][0], place[a][1] - place[b][1])

routes = [[1, 2], [4]]
print("3 after 2:", round(insert_cost([1, 2], 2, 3, dist), 2))
print("3 after 4:", round(insert_cost([4], 1, 3, dist), 2))
greedy_insert(routes, [3, 5], dist)
print("routes:", routes)

import json
from truck_drone import model
from truck_drone.prism.alns import route_tardiness

problem = model.Problem(json.load(open("instances/C101_A.json")), 12, 50.0)
print("[1, 2, 3]:", round(route_tardiness(problem, [1, 2, 3]), 2))
print("[2, 3, 1]:", round(route_tardiness(problem, [2, 3, 1]), 2))

from truck_drone.prism.alns import tw_insert

a = [[2, 1]]
greedy_insert(a, [3], problem.dist)
print("greedy:", a, round(route_tardiness(problem, a[0]), 2))

b = [[2, 1]]
tw_insert(problem, b, [3], 10)
print("tw:    ", b, round(route_tardiness(problem, b[0]), 2))

from truck_drone.prism.alns import related_removal

ids = list(problem.ids)
routes = []
for k in range(0, 100, 10):
    routes.append(ids[k:k + 10])
removed = related_removal(problem, routes, 8, random.Random(1))
print("related:", removed)
print("left:", len(ids) - len(removed), sum(len(r) for r in routes))
