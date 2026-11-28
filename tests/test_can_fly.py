import json

from truck_drone import model
from truck_drone.prism.decoder import Decoder

f = open("instances/R101_A.json")
instance = json.load(f)
f.close()

problem = model.Problem(instance)
decoder = Decoder(problem)

print("khach 53, gan kho:", decoder.can_fly(0, 53, 0))
print("khach 50, sat gioi han:", decoder.can_fly(0, 50, 0))
print("khach 59, qua xa:", decoder.can_fly(0, 59, 0))
print("khach 65, rat xa:", decoder.can_fly(0, 65, 0))

early = problem.flight(0, 53, 23, 0)
late = problem.flight(0, 53, 23, 1000000000)
print("bay som: nang luong", round(early[0], 3), "lo lung", round(early[1], 1))
print("bay muon: nang luong", round(late[0], 3), "lo lung", round(late[1], 1))
print("thu hoi o khach 23:", decoder.can_fly(0, 53, 23))
