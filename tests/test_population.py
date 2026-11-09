import json
import random

from truck_drone import model
from truck_drone.prism.decoder import Decoder
from truck_drone.prism.population import Population

f = open("instances/R101_A.json")
instance = json.load(f)
f.close()

problem = model.Problem(instance)
decoder = Decoder(problem)
population = Population(decoder, 5, random.Random(1))

print("Khoi tao moi, co xet cua so thoi gian:")
for member in population.members:
    solution = member.result.solution
    print("  route:", len(member.routes), "tre:", round(solution["tardiness"], 1), "vi pham:", round(member.violation, 2))

tour = population.varied_tour(0)
old = decoder.decode(tour)
print("Cach cu, chi xet tai trong:")
print("  route:", len(old.routes), "tre:", round(old.result.solution["tardiness"], 1), "vi pham:", round(old.violation, 2))
