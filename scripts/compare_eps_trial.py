#!/usr/bin/env python3
"""Compare the 1-seed trial of EPS-AMOSA-ALNS with the 10 PRISM-HGS seeds.

HV uses the same formula as summarize.py. The reference pool is every run of
PRISM-HGS and the three GA+ baselines plus the trial runs.
"""

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize  # noqa: E402


def dominates(p, q):
    return p[0] <= q[0] and p[1] <= q[1] and p != q


trial = summarize.load("results/eps_trial_6x1")
main = summarize.load("results/main_lit_cmp_ga3")
runs = {}
for name in sorted(trial):
    runs[name] = dict(main[name])
    runs[name].update(trial[name])
summarize.indicators(runs)

print("| Instance | HV PRISM | min | max | HV EPS | T EPS | E EPS | Tmin PRISM | Emin PRISM | PRISM better | EPS better |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for name in runs:
    prism = runs[name]["PRISM-HGS"]
    eps = runs[name]["EPS-AMOSA-ALNS"][0]
    assert len(eps["front"]) == 1          # every trial run returned one solution
    q = eps["front"][0]
    hv = [r["hv"] / summarize.HV_MAX for r in prism]
    # PRISM fronts with a point that dominates q, and fronts fully dominated by q
    better = sum(any(dominates(p, q) for p in r["front"]) for r in prism)
    worse = sum(len(r["front"]) > 0 and all(dominates(q, p) for p in r["front"]) for r in prism)
    fronts = [r["front"] for r in prism if r["front"]]
    t_min = statistics.mean(min(p[0] for p in f) for f in fronts)
    e_min = statistics.mean(min(p[1] for p in f) for f in fronts)
    print("| %s | %.3f | %.3f | %.3f | %.3f | %.0f | %.1f | %.0f | %.1f | %d/%d | %d/%d |" % (
        name, statistics.mean(hv), min(hv), max(hv), eps["hv"] / summarize.HV_MAX, q[0], q[1], t_min, e_min,
        better, len(prism), worse, len(prism)))
