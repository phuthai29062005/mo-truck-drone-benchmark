#!/usr/bin/env python3
"""Quick HV comparison between result folders (development only).

Per instance, the reference point is 1.1 x the worst objective values of the
union of all fronts found in the given folders, after normalising by the
union's ideal and nadir; HV is in [0, 1.21].
Usage: python scripts/quick_compare.py results/dev/a/PRISM-HGS results/dev/b/PRISM-HGS
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import filter_nondominated, hypervolume_2d  # noqa: E402

folders = [Path(a) for a in sys.argv[1:]]
runs = defaultdict(dict)        # instance -> folder -> list of fronts
for folder in folders:
    for f in sorted(folder.glob("*.json")):
        data = json.load(open(f))
        front = [[p["makespan"], p["energy"]] for p in data["pareto_front"]]
        runs[data["instance"]].setdefault(str(folder), []).append(front)

totals = defaultdict(list)
for name in sorted(runs):
    union = [p for fronts in runs[name].values() for front in fronts for p in front]
    if not union:
        continue
    lo = [min(p[m] for p in union) for m in range(2)]
    hi = [max(p[m] for p in union) for m in range(2)]
    span = [max(hi[m] - lo[m], 1e-9) for m in range(2)]
    row = [name]
    for folder in folders:
        fronts = runs[name].get(str(folder), [])
        hvs = [hypervolume_2d([[(p[m] - lo[m]) / span[m] for m in range(2)] for p in front], [1.1, 1.1])
               for front in fronts]
        feasible = sum(1 for front in fronts if front)
        if hvs:
            totals[str(folder)].append(statistics.mean(hvs))
            row.append("%.3f (%d/%d)" % (statistics.mean(hvs), feasible, len(fronts)))
        else:
            row.append("-")
    print("  ".join("%-22s" % x for x in row))
print("mean HV  " + "  ".join("%s %.3f" % (Path(k).parent.name, statistics.mean(v)) for k, v in totals.items()))
