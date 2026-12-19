#!/usr/bin/env python3
"""Resumable benchmark runner: every (algorithm, instance, seed) is one job.

Each finished job is written at once to <out>/<ALGO>/<instance>_s<seed>.json,
and jobs whose file already exists are skipped, so the runner can be killed
and restarted. All algorithms get the same wall-clock budget.

Example:
  python scripts/run_experiments.py --config config/experiment.json \
      --algorithms NSGA-II NSGA-III MOEA/D --out results/v1
"""

import argparse
import json
import multiprocessing
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from truck_drone.model import Problem  # noqa: E402

ALGORITHMS = ("NSGA-II", "NSGA-III", "MOEA/D", "PRISM-HGS", "NSALNS",
              "NSGA-II+", "NSGA-III+", "MOEA/D+", "NSALNS+")


def folder_name(algorithm):
    return algorithm.replace("/", "_")


def run_prism(problem, seed, budget, options):
    from truck_drone.prism import PrismHGS
    started = time.perf_counter()
    algorithm = PrismHGS(problem, seed=seed, generations=10 ** 9,
                         time_limit=budget, **options)
    archive = algorithm.run()
    runtime = time.perf_counter() - started
    members = sorted(archive.members, key=lambda m: m.objectives)
    front = [dict(id=k, **m.result.solution) for k, m in enumerate(members, 1)]
    history = [dict(seconds=t, evaluations=n, points=pts) for t, n, pts in algorithm.history]
    return dict(status="ok" if front else "no_feasible_solution", pareto_front=front,
                n_evaluations=algorithm.steps, runtime_seconds=runtime, history=history)


def run_baseline(problem, algorithm, seed, budget, population):
    from truck_drone.algorithms import optimize
    # The evaluation cap is far above what fits in the time budget, so time binds.
    return optimize(problem, algorithm, population, 10 ** 9, budget, seed)


def run_nsalns(problem, seed, budget):
    # Peng et al. (2025) NSALNS, adapted to this model (see truck_drone/nsalns.py).
    from truck_drone.nsalns import optimize
    return optimize(problem, seed=seed, time_limit=budget)


def run_literature_baseline(problem, algorithm, seed, budget, population):
    # Baselines strengthened with literature techniques only (truck_drone/lit_baselines.py).
    from truck_drone.lit_baselines import optimize
    return optimize(problem, algorithm, population, budget, seed)


def run_nsalns_plus(problem, seed, budget):
    from truck_drone.nsalns_plus import optimize
    return optimize(problem, seed=seed, time_limit=budget)


def job(task):
    algorithm, instance_path, seed, out_file, config = task
    if out_file.exists():
        return "skip", out_file
    try:
        with open(instance_path) as f:
            instance = json.load(f)
        problem = Problem(instance, eps_L=config["eps_L"])
        budget = config["time_limit_seconds"]
        if algorithm == "PRISM-HGS":
            result = run_prism(problem, seed, budget, config.get("prism_options", {}))
        elif algorithm == "NSALNS":
            result = run_nsalns(problem, seed, budget)
        elif algorithm == "NSALNS+":
            result = run_nsalns_plus(problem, seed, budget)
        elif algorithm.endswith("+"):
            result = run_literature_baseline(problem, algorithm, seed, budget, config["population_size"])
        else:
            result = run_baseline(problem, algorithm, seed, budget, config["population_size"])
        result.update(instance=instance_path.stem, algorithm=algorithm, seed=seed,
                      n_pairs=problem.n_pairs, eps_L=problem.eps_L,
                      time_limit=budget, git_label=config.get("label", ""))
        out_file.parent.mkdir(parents=True, exist_ok=True)
        temporary = out_file.with_suffix(".tmp")
        with open(temporary, "w") as f:
            json.dump(result, f, allow_nan=False)
        os.replace(temporary, out_file)   # a half-written file never looks finished
        return "done", out_file
    except Exception:
        return "error", f"{algorithm} {instance_path.stem} s{seed}\n{traceback.format_exc()}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "experiment.json")
    parser.add_argument("--algorithms", nargs="+", choices=ALGORITHMS, required=True)
    parser.add_argument("--instances", nargs="*", help="Instance names; default: the config's list")
    parser.add_argument("--seeds", nargs="*", type=int, help="Default: the config's seeds")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, help="Default: the config's workers")
    parser.add_argument("--time", type=float, help="Override the per-run time budget (s)")
    parser.add_argument("--prism-options", type=json.loads, help='JSON dict, e.g. \'{"route_dp": true}\'')
    parser.add_argument("--instance-dir", type=Path, default=ROOT / "instances",
                        help="Folder with the instance files; default: instances/")
    args = parser.parse_args()

    config = json.load(open(args.config))
    if args.time is not None:
        config["time_limit_seconds"] = args.time
    if args.prism_options is not None:
        config["prism_options"] = args.prism_options
    names = args.instances or config["instances"]
    seeds = args.seeds or config["seeds"]
    workers = args.workers or config["workers"]
    tasks = []
    for name in names:
        for seed in seeds:
            for algorithm in args.algorithms:
                out_file = args.out / folder_name(algorithm) / f"{name}_s{seed}.json"
                if not out_file.exists():
                    tasks.append((algorithm, args.instance_dir / f"{name}.json", seed, out_file, config))
    print(f"{len(tasks)} jobs to run, {workers} workers, {config['time_limit_seconds']} s each", flush=True)
    started = time.time()
    with multiprocessing.Pool(workers, maxtasksperchild=1) as pool:
        for k, (status, info) in enumerate(pool.imap_unordered(job, tasks), 1):
            print(f"[{k}/{len(tasks)} {time.time() - started:.0f}s] {status} {info}", flush=True)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
