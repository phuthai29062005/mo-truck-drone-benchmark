"""NSGA-III: budget, repeatability, feasibility, precheck and selection.

Run: PYTHONPATH=. python3 -m unittest discover -s tests -v
"""

import json
import random
import unittest
from pathlib import Path

from scripts.validate_solution import validate_front
from test_model import instance
from truck_drone.model import Evaluation, Problem
from truck_drone.nsga3 import Individual, dominates, normalize, optimize, survival


def ind(f, cv=0):
    return Individual(None, Evaluation(dict(makespan=f[0], energy=f[1]), cv, []))


class NSGAIIITests(unittest.TestCase):
    def test_budget_repeatability_and_feasibility(self):
        for variant in ("A_natural", "B_forced"):
            p = Problem(instance(variant), n_pairs=2)
            with self.subTest(variant=variant):
                a = optimize(p, 12, 61, 30, seed=7)
                b = optimize(p, 12, 61, 30, seed=7)
                self.assertEqual(a["n_evaluations"], 61)
                self.assertEqual(a["status"], "ok")
                self.assertEqual(a["pareto_front"], b["pareto_front"])
                a.update(n_pairs=2)
                self.assertEqual(validate_front(p.instance, a)[0], [])

    def test_precheck_stops_before_search(self):
        # One pair cannot carry the total demand of any Solomon instance.
        for path in (Path(__file__).resolve().parents[1] / "instances").glob("*.json"):
            result = optimize(Problem(json.loads(path.read_text()), 1), max_evaluations=100)
            self.assertEqual(result["status"], "infeasible_precheck")
            self.assertEqual(result["n_evaluations"], 0)
            self.assertEqual(result["pareto_front"], [])

    def test_feasible_dominates_infeasible(self):
        feasible, infeasible = ind((10, 10)), ind((1, 1), .1)
        self.assertTrue(dominates(feasible, infeasible))
        self.assertFalse(dominates(infeasible, feasible))

    def test_survival_and_degenerate_normalization(self):
        points = [ind((0, 5)), ind((1, 4)), ind((2, 3)), ind((3, 2)), ind((4, 1)), ind((5, 0)), ind((6, 6))]
        selected = survival(points, 4, random.Random(4))
        self.assertEqual(len(selected), 4)
        self.assertNotIn(points[-1], selected)
        self.assertEqual(normalize([(2, 2), (2, 2)]), [(0, 0), (0, 0)])
        self.assertEqual(normalize([(1, 3), (3, 1)]), [(0, 1), (1, 0)])

    def test_timeout(self):
        result = optimize(Problem(instance(), 2), population_size=100,
                          max_evaluations=100, time_limit=1e-9)
        self.assertEqual(result["n_evaluations"], 0)
        self.assertEqual(result["status"], "no_feasible_solution")


if __name__ == "__main__":
    unittest.main()
