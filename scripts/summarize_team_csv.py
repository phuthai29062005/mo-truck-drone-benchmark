#!/usr/bin/env python3
"""Average the team's two HV files (112 instances x 5 seeds) per family.

The HV in each file is scaled on the runs of that one algorithm only, so the
two HV columns are not on the same scale. Only the feasible counts compare.
"""

import csv
import re

FILES = ["results/team_csv_112/prism_hgs.csv", "results/team_csv_112/eps_amosa_alns.csv"]


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return {row["instance"]: row for row in csv.DictReader(f)}


def mean(values):
    return sum(values) / len(values)


tables = [read(path) for path in FILES]
names = list(tables[0])
assert set(names) == set(tables[1])

groups = [(f, [n for n in names if re.match(r"[A-Z]+\d", n).group() == f]) for f in ["C1", "C2", "R1", "R2", "RC1", "RC2"]]
groups.append(("Biến thể A", [n for n in names if n.endswith("_A")]))
groups.append(("Biến thể B", [n for n in names if n.endswith("_B")]))
groups.append(("Tất cả", names))

print("| Họ | Số instance | HV PRISM | HV EPS | std PRISM | std EPS | feasible PRISM | feasible EPS |")
print("|---|---|---|---|---|---|---|---|")
for label, group in groups:
    cells = [label, str(len(group))]
    for column in ["hv_mean", "hv_std"]:
        for t in tables:
            cells.append("%.3f" % mean([float(t[n][column]) for n in group]))
    for t in tables:
        cells.append("%d/%d" % (sum(int(t[n]["n_feasible"]) for n in group), 5 * len(group)))
    print("| " + " | ".join(cells) + " |")
