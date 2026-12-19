#!/usr/bin/env python3
# python scripts/bks_gap.py results/nodrone_A data/solomon_bks_sintef.json
# Only meaningful for runs on instances_nodrone/ (truck energy = rate x distance).
# Per instance and algorithm: smallest total truck distance over all seeds (with its trucks),
# mean over seeds of each run's smallest distance, and the gap of that mean to the SINTEF BKS.
import json, glob, statistics, sys
from collections import defaultdict
folder, bks_file = sys.argv[1], sys.argv[2]
bks = json.load(open(bks_file))["best_known"]
rate = 0.11212457165893974          # truck energy per distance unit (instance drone_params)
runs = defaultdict(dict)
for f in glob.glob(folder + "/*/*.json"):
    d = json.load(open(f))
    if not d["pareto_front"]:
        continue
    s = min(d["pareto_front"], key=lambda s: s["energy"])
    trucks = sum(1 for r in s["routes"] if len(r["truck_route"]) > 2)
    runs[d["instance"]].setdefault(d["algorithm"], []).append((s["energy"] / rate, trucks))
algs = []
for a in ["PRISM-HGS", "NSGA-II", "NSGA-III", "MOEA/D", "NSALNS", "NSGA-II+", "NSGA-III+", "MOEA/D+", "NSALNS+"]:
    if any(a in v for v in runs.values()):
        algs.append(a)
print("| Instance | BKS (xe, quãng đường) | " + " | ".join(algs) + " |")
print("|---" * (len(algs) + 2) + "|")
gaps = defaultdict(list)
for name in sorted(runs, key=lambda n: (n.rstrip("_A").rstrip("0123456789"), n)):
    b = bks[name.split("_")[0]]
    cells = []
    for a in algs:
        rs = runs[name].get(a, [])
        if not rs:
            cells.append("–"); continue
        best = min(rs)
        mean = statistics.mean(r[0] for r in rs)
        gap = 100 * (mean / b["distance"] - 1)
        gaps[a].append(gap)
        cells.append(f"{best[0]:.1f} ({best[1]} xe); tb {mean:.1f} ({gap:+.1f}%)")
    print(f"| {name} | {b['vehicles']}, {b['distance']} | " + " | ".join(cells) + " |")
print("| **Trung bình gap** | | " + " | ".join(f"{statistics.mean(gaps[a]):+.1f}%" if gaps[a] else "–" for a in algs) + " |")
