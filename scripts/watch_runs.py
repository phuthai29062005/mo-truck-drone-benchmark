"""Watch a results folder and print one line per instance as soon as every
algorithm has finished every seed on it.

    python3 scripts/watch_runs.py config/experiment_main_lit.json results/main_lit

Per instance it prints, for each algorithm: feasible runs / seeds and the
mean of the smallest makespan and smallest energy over the feasible runs.
PRISM-HGS is read from results/v4 (same seeds) for comparison.
"""
import glob
import json
import sys
import time

config_path = sys.argv[1]
folder = sys.argv[2]
prism_folder = "results/v4/PRISM-HGS"
algorithms = ["NSGA-II+", "NSGA-III+", "MOEA/D+", "NSALNS+"]

config = json.load(open(config_path))
instances = config["instances"]
seeds = config["seeds"]


def file_of(algorithm, instance, seed):
    return "%s/%s/%s_s%d.json" % (folder, algorithm.replace("/", "_"), instance, seed)


def describe(paths):
    """'feasible/total  T_min / E_min' for a list of result files."""
    feasible = 0
    t_values = []
    e_values = []
    for path in paths:
        data = json.load(open(path))
        front = data["pareto_front"]
        if front:
            feasible += 1
            t_values.append(min(p["makespan"] for p in front))
            e_values.append(min(p["energy"] for p in front))
    if not t_values:
        return "%d/%d  không khả thi" % (feasible, len(paths))
    return "%d/%d  T %.0f  E %.1f" % (feasible, len(paths),
                                      sum(t_values) / len(t_values), sum(e_values) / len(e_values))


printed = set()
print("Theo dõi %s: %d instance x %d seed x %d thuật toán" % (folder, len(instances), len(seeds), len(algorithms)))
print("Mỗi ô: số lần khả thi / số seed, makespan nhỏ nhất (T) và năng lượng nhỏ nhất (E), trung bình qua lần khả thi")
print()
while len(printed) < len(instances):
    for instance in instances:
        if instance in printed:
            continue
        paths = {}
        complete = True
        for algorithm in algorithms:
            paths[algorithm] = [file_of(algorithm, instance, seed) for seed in seeds]
            for path in paths[algorithm]:
                if not glob.glob(path):
                    complete = False
        if not complete:
            continue
        printed.add(instance)
        prism = ["%s/%s_s%d.json" % (prism_folder, instance, seed) for seed in seeds]
        print("[%s] %s xong (%d/%d instance)" % (time.strftime("%H:%M"), instance, len(printed), len(instances)))
        print("    %-10s %s" % ("PRISM-HGS", describe(prism)))
        for algorithm in algorithms:
            print("    %-10s %s" % (algorithm, describe(paths[algorithm])))
        print(flush=True)
    time.sleep(15)
print("Đã chạy xong tất cả.")
