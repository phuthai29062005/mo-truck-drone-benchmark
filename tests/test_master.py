import json
from truck_drone import model
from truck_drone.prism.decoder import Decoder
from truck_drone.prism.master import RoutePool

problem = model.Problem(json.load(open("instances/C101_A.json")), 12, 50.0)
pool = RoutePool(problem, Decoder(problem))
pool.add_route([2, 3, 1])
pool.add_route([1, 2, 3])
pool.add_route([2, 3, 1])
print("pool size:", len(pool.routes))
for key in pool.routes:
    m, e, l = pool.routes[key]
    print(key, "time %.2f  energy %.1f  late %.2f" % (m, e, l))

for route in ([2, 3], [1], [2], [3], [3, 1]):
    pool.add_route(route)
for key in pool.routes:
    m, e, l = pool.routes[key]
    print(key, "time %.2f  energy %.1f  late %.2f" % (m, e, l))
print("tau 200:", pool.solve([1, 2, 3], 200))
print("tau 150:", pool.solve([1, 2, 3], 150))
