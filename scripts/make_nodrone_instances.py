#!/usr/bin/env python3
"""Copy type-A instances with the drone turned off (no customer may be served by drone).

The original files in instances/ are not touched. The copies go to instances_nodrone/
with the same file names, so the result files keep the same instance names.

  python scripts/make_nodrone_instances.py C101_A R101_A
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
source_folder = ROOT / "instances"
target_folder = ROOT / "instances_nodrone"
target_folder.mkdir(exist_ok=True)

for name in sys.argv[1:]:
    with open(source_folder / f"{name}.json") as f:
        instance = json.load(f)
    if not instance["variant"].startswith("A"):
        print("skip (not type A):", name)
        continue
    # No customer is drone-eligible, so no algorithm can launch a drone.
    for customer in instance["customers"]:
        customer["drone_eligible"] = False
        customer["forced_drone"] = False
    instance["drone_eligible_set"] = []
    instance["forced_drone_only"] = []
    instance["variant"] = "A_nodrone"
    with open(target_folder / f"{name}.json", "w") as f:
        json.dump(instance, f, indent=1)
    print("written:", target_folder / f"{name}.json")
