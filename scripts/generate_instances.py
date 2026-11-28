"""
Build the benchmark from Solomon's 56 VRPTW instances with 100 customers.

data/solomon/*.txt are Solomon's files, unchanged. Coordinates, demands, time
windows, truck service times, truck capacity and fleet size are copied from them.
Only the drone side is added: drone parameters, the drone service time, which
customers a drone can carry, and the flexible rendezvous sites.

Each instance has 2 variants, identical except for "variant":
  _A.json - Solomon as it is: every customer can be reached by truck
  _B.json - 15% of the customers have no road access and must be served by drone
"""

import json
import math
import os
import random
import re

# ============================================================
# DRONE AND TRUCK PARAMETERS
# Units: 1 distance unit = 0.5 km, 1 time unit = 1 minute, demand in kg,
# energy in full drone batteries (1.0 = 3.9688 kWh).
# Solomon's files use a truck speed of 1 distance unit per time unit, and 30 km/h
# is 0.5 km per minute, so none of Solomon's numbers need rescaling.
# Every value is traced to a source in docs/problem_specification.md, section 11.
# ============================================================
KM_PER_UNIT = 0.5
BATTERY_KWH = 2 * 1.9844        # two DB2000 packs
HOVER_EMPTY_MIN = 29            # FlyCart 30, dual battery, no payload
HOVER_30KG_MIN = 18             # FlyCart 30, dual battery, 30 kg payload
FULL_CHARGE_MIN = 60            # 1C charging
ETA_C = 0.81                    # battery 90% x charging 90%
TRUCK_KWH_PER_KM = 0.10 * 8.9   # 0.10 L/km gasoline x 8.9 kWh/L
SERVICE_DRONE = 1.5             # 90 s at the customer

DRONE_PARAMS = {
    "drone_speed": 0.9 / KM_PER_UNIT,       # 15 m/s
    "truck_speed": 0.5 / KM_PER_UNIT,       # 30 km/h
    "battery_max": 1.0,
    "battery_min": 0.2,
    # The model multiplies these rates by eta_c, so dividing keeps 1C at the pack.
    "charge_rate_stopped": 1 / FULL_CHARGE_MIN / ETA_C,
    "charge_rate_moving": 1 / FULL_CHARGE_MIN / ETA_C,
    "eta_c": ETA_C,
    "launch_time": 1.0,
    "recovery_time": 1.0,
    "drone_payload_cap": 30,
    "P0": 1 / HOVER_EMPTY_MIN,
    "alpha": (1 / HOVER_30KG_MIN - 1 / HOVER_EMPTY_MIN) / 30,
    "hover_power": 1 / HOVER_EMPTY_MIN,
    "detour_factor": 1.0,                   # Solomon's roads are straight lines
    "truck_energy_rate": TRUCK_KWH_PER_KM * KM_PER_UNIT / BATTERY_KWH,
    "forced_drone_pct": 0.15,
}

N_CUSTOMERS = 100
N_SITES = 10

HERE = os.path.dirname(os.path.abspath(__file__))
SOLOMON = os.path.join(HERE, "..", "data", "solomon")
OUT = os.path.join(HERE, "..", "instances")


# ============================================================
# Read one Solomon file
# ============================================================
def read_solomon(path):
    with open(path) as f:
        lines = [line.strip() for line in f]

    # The two numbers sit two lines below the word VEHICLE.
    vehicle = next(i for i, line in enumerate(lines) if line.upper().startswith("VEHICLE"))
    fleet, capacity = lines[vehicle + 2].split()

    # Node lines are exactly seven whole numbers: id, x, y, demand, ready, due, service.
    rows = []
    for line in lines:
        if re.fullmatch(r"\d+(\s+\d+){6}", line):
            rows.append([int(value) for value in line.split()])
    if [row[0] for row in rows] != list(range(N_CUSTOMERS + 1)):
        raise ValueError(f"{path}: expected nodes 0 to {N_CUSTOMERS}")
    return int(fleet), int(capacity), rows


# ============================================================
# Drone side
# ============================================================
def can_reach(distance, demand):
    """Can a drone fly loaded over this distance and back empty on the usable battery?"""
    p = DRONE_PARAMS
    minutes = distance / p["drone_speed"]
    energy = (p["P0"] + p["alpha"] * demand) * minutes + p["P0"] * minutes
    return energy <= p["battery_max"] - p["battery_min"]


def gen_flex_sites(rng):
    sites = []
    for i in range(N_SITES):
        x = round(rng.uniform(10, 90), 1)
        y = round(rng.uniform(10, 90), 1)
        sites.append({"id": f"F{i+1}", "x": x, "y": y})
    return sites


# ============================================================
# Build one instance
# ============================================================
def build_instance(name, path):
    fleet, capacity, rows = read_solomon(path)
    depot = rows[0]

    # The instance name fixes the random stream, so every run gives the same files.
    rng = random.Random(name)
    flex_sites = gen_flex_sites(rng)

    # A drone is launched from the truck, so what it needs is a launch point within
    # range: the depot, a site or another customer. The payload is the real limit.
    points = [(row[1], row[2]) for row in rows] + [(s["x"], s["y"]) for s in flex_sites]
    drone_feasible = []
    for i in range(1, N_CUSTOMERS + 1):
        demand = rows[i][3]
        nearest = min(math.dist(points[i], point) for k, point in enumerate(points) if k != i)
        if demand <= DRONE_PARAMS["drone_payload_cap"] and can_reach(nearest, demand):
            drone_feasible.append(i)

    # Forced-drone set (Type B): customers cut off from the road network.
    n_forced = int(N_CUSTOMERS * DRONE_PARAMS["forced_drone_pct"])
    forced_drone = sorted(rng.sample(drone_feasible, n_forced))

    customers = []
    for i in range(1, N_CUSTOMERS + 1):
        customers.append({
            "id": i,
            "x": rows[i][1],
            "y": rows[i][2],
            "demand": rows[i][3],
            "ready_time": rows[i][4],
            "due_time": rows[i][5],
            "service_time": rows[i][6],
            "service_drone": SERVICE_DRONE,
            "drone_eligible": i in drone_feasible,
            "truck_only": i not in drone_feasible,
            "forced_drone": i in forced_drone,
        })

    return {
        "name": name,
        "n_customers": N_CUSTOMERS,
        "depot": {"x": depot[1], "y": depot[2]},
        "truck_capacity": capacity,
        "fleet_size": fleet,
        "horizon": depot[5],
        "customers": customers,
        "flexible_sites": flex_sites,
        "drone_params": DRONE_PARAMS,
        "drone_eligible_set": drone_feasible,
        "forced_drone_only": forced_drone,
    }


# ============================================================
# Generate all
# ============================================================
def main():
    os.makedirs(OUT, exist_ok=True)
    names = sorted(f[:-4] for f in os.listdir(SOLOMON) if f.endswith(".txt"))
    for file_name in names:
        name = file_name.upper()
        inst = build_instance(name, os.path.join(SOLOMON, file_name + ".txt"))
        for suffix, variant in (("A", "A_natural"), ("B", "B_forced")):
            with open(os.path.join(OUT, f"{name}_{suffix}.json"), "w") as f:
                json.dump({**inst, "variant": variant}, f, indent=2)
    print(f"Total: {len(names)} instances -> {len(names) * 2} JSON (A+B variants)")


if __name__ == "__main__":
    main()
