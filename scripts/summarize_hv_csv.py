#!/usr/bin/env python3
"""Export one HV statistics row per instance after all configured runs exist."""

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

from evaluate import benchmark_hypervolumes
from run_experiments import folder_name


def load_front(path, expected):
    data = json.loads(path.read_text(encoding="utf-8"))
    for key, value in expected.items():
        if data.get(key) != value:
            raise ValueError(f"{path}: {key}={data.get(key)!r}, expected {value!r}")
    front = []
    for point in data["pareto_front"]:
        objectives = (point["makespan"], point["energy"])
        if any(not math.isfinite(value) for value in objectives):
            raise ValueError(f"{path}: non-finite objective")
        front.append(objectives)
    expected_statuses = {"ok"} if front else {"no_feasible_solution", "infeasible_precheck"}
    if data.get("status") not in expected_statuses:
        raise ValueError(f"{path}: status {data.get('status')!r} inconsistent with front")
    return front


def write_summary(folder, config, algorithm, output):
    seeds = config["seeds"]
    if len(seeds) < 2 or len(seeds) != len(set(seeds)):
        raise ValueError("The configuration must specify at least two distinct seeds")
    if len(config["instances"]) != len(set(config["instances"])):
        raise ValueError("The configuration must specify distinct instance names")
    algorithm_dir = folder / folder_name(algorithm)
    paths = {
        name: [algorithm_dir / f"{name}_s{seed}.json" for seed in seeds]
        for name in config["instances"]
    }
    missing = [path for instance_paths in paths.values() for path in instance_paths if not path.is_file()]
    if missing:
        examples = ", ".join(path.name for path in missing[:5])
        raise ValueError(f"{len(missing)} result files missing ({examples}); rerun with the same output directory")

    seed_fields = [f"hv_seed_{seed}" for seed in seeds]
    fields = ["instance", "algorithm", "time_limit_s", "n_seeds", "n_feasible",
              *seed_fields, "hv_mean", "hv_variance", "hv_std", "hv_mean_pm_variance"]
    budget = config["time_limit_seconds"]
    rows = []
    for name, instance_paths in paths.items():
        fronts = [
            load_front(path, dict(instance=name, seed=seed, algorithm=algorithm,
                                  time_limit=budget, eps_L=config["eps_L"]))
            for seed, path in zip(seeds, instance_paths)
        ]
        values = benchmark_hypervolumes(fronts)
        mean = statistics.mean(values)
        variance = statistics.variance(values)
        rows.append(dict(instance=name, algorithm=algorithm, time_limit_s=budget,
                         n_seeds=len(seeds), n_feasible=sum(bool(front) for front in fronts),
                         hv_mean=mean, hv_variance=variance, hv_std=math.sqrt(variance),
                         hv_mean_pm_variance=f"{mean:.6f} ± {variance:.6f}",
                         **dict(zip(seed_fields, values))))

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(output)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Raw benchmark output directory")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--algorithm", default="EPS-AMOSA-ALNS")
    parser.add_argument("--time", type=float, help="Budget override used by the runner")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if args.time is not None:
            config["time_limit_seconds"] = args.time
        count = write_summary(args.folder, config, args.algorithm, args.out)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"HV summary: {error}\n")
    print(f"Wrote {count} instances to {args.out}", flush=True)


if __name__ == "__main__":
    main()
