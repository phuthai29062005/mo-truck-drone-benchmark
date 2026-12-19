#!/usr/bin/env python3
"""Replay every solution of every result file with the independent validator.

  python scripts/validate_results.py results/v1
  python scripts/validate_results.py results/nodrone_A instances_nodrone   (other instance folder)
Prints, per algorithm, how many fronts and solutions were checked and any errors.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.validate_solution import validate_front  # noqa: E402

folder = Path(sys.argv[1])
instance_folder = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "instances"
instances = {}
fronts, solutions, bad = Counter(), Counter(), Counter()
examples = []
for path in sorted(folder.glob("*/*.json")):
    data = json.load(open(path))
    if not data["pareto_front"]:
        continue
    name = data["instance"]
    if name not in instances:
        instances[name] = json.load(open(instance_folder / f"{name}.json"))
    algorithm = data["algorithm"]
    errors, _ = validate_front(instances[name], data)
    fronts[algorithm] += 1
    solutions[algorithm] += len(data["pareto_front"])
    if errors:
        bad[algorithm] += 1
        examples.append(f"{path}: {errors[:2]}")
for algorithm in sorted(fronts):
    print(f"{algorithm}: {fronts[algorithm]} fronts, {solutions[algorithm]} solutions, fronts with errors: {bad[algorithm]}")
for line in examples[:10]:
    print(line)
