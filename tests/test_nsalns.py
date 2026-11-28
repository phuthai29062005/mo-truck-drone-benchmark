import collections
import json
import unittest
from pathlib import Path

from scripts.validate_solution import validate_front
from truck_drone.model import Problem
from truck_drone.nsalns import DRONE, TRUCK, NSALNS, optimize

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    with open(ROOT / "instances" / f"{name}.json") as f:
        return json.load(f)


class NSALNSTests(unittest.TestCase):
    def check_plan(self, problem, solution):
        served = collections.Counter(c for items in solution for _, c in items)
        self.assertEqual(sorted(served), sorted(problem.ids))
        self.assertTrue(all(n == 1 for n in served.values()))
        for items in solution:
            for p in range(1, len(items)):
                self.assertFalse(items[p][0] == DRONE and items[p - 1][0] == DRONE)
            for kind, c in items:
                if c in problem.forced:
                    self.assertEqual(kind, DRONE)
                if kind == DRONE:
                    self.assertIn(c, problem.eligible)

    def test_initial_serves_everyone_once(self):
        for name in ("C101_A", "R101_B", "RC205_B"):
            problem = Problem(load(name))
            for seed in (1, 2):
                self.check_plan(problem, NSALNS(problem, seed=seed).initial())

    def test_initial_feasible_on_variant_a(self):
        for name in ("C101_A", "R101_A", "RC201_A", "R205_A"):
            problem = Problem(load(name))
            algorithm = NSALNS(problem, seed=1)
            self.assertEqual(algorithm.evaluate(algorithm.initial()).violation, 0.0)

    def test_operators_keep_plan_valid(self):
        problem = Problem(load("R101_B"))
        algorithm = NSALNS(problem, seed=3)
        solution = algorithm.initial()
        ops = [algorithm.op1_relocate, algorithm.op2_swap, algorithm.op3_move_sortie, algorithm.op4_balance]
        for step in range(200):
            new = ops[step % 4]([list(items) for items in solution])
            if new is not None:
                solution = algorithm.adjust(new)
                self.check_plan(problem, solution)

    def test_front_replays(self):
        data = load("R205_A")
        result = optimize(Problem(data), seed=1, max_iterations=300)
        self.assertEqual(result["status"], "ok")
        result.update(instance="R205_A", algorithm="NSALNS", seed=1, n_pairs=25, eps_L=50.0)
        errors, _ = validate_front(data, result)
        self.assertEqual(errors, [])
        fronts = [(p["makespan"], p["energy"]) for p in result["pareto_front"]]
        for a in fronts:
            self.assertFalse(any(b != a and b[0] <= a[0] and b[1] <= a[1] for b in fronts))

    def test_same_seed_same_result(self):
        problem = Problem(load("C101_A"))
        a = optimize(problem, seed=5, max_iterations=200)
        b = optimize(problem, seed=5, max_iterations=200)
        self.assertEqual([(p["makespan"], p["energy"]) for p in a["pareto_front"]],
                         [(p["makespan"], p["energy"]) for p in b["pareto_front"]])


if __name__ == "__main__":
    unittest.main()
