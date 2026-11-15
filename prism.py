import json
import os
from truck_drone import model
from truck_drone.prism import PrismHGS

os.system("clear")
f = open("instances/C101_A.json")
instance = json.load(f)
f.close()

problem = model.Problem(instance)    # fleet_size from the instance (25)
algorithm = PrismHGS(problem, seed=42)
archive = algorithm.run()

print("pareto points:", len(archive))
for individual in archive.members:
    print("  makespan", individual.objectives[0], "| energy", individual.objectives[1])
