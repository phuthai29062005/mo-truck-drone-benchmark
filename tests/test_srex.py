import json

from truck_drone import model
from truck_drone.prism.decoder import Decoder

f = open("instances/C101_A.json")
instance = json.load(f)
f.close()

problem = model.Problem(instance, 12, 50.0)
decoder = Decoder(problem)

tour = list(problem.ids)
routes = decoder.split(tour)
a = decoder.decode_routes(routes)
print("binh thuong:", len(a.routes), "route, vi pham", round(a.violation, 2))

big = [routes[0] + routes[1]] + routes[2:]
b = decoder.decode_routes(big)
print("gop 2 route:", len(b.routes), "route, vi pham", round(b.violation, 2))
print("co loi qua tai:", b.result.errors[0])

c = decoder.decode_routes(routes + [[]])
print("them route rong:", len(c.routes), "route")