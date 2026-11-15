"""Feasibility, objectives, Pareto dominance and quality indicators.

Run: PYTHONPATH=. python -m unittest discover -s tests -p "test_core.py" -v
"""

import json
import math
import random
import unittest

from scripts.evaluate import epsilon_indicator, filter_nondominated, hypervolume_2d, igd_plus, spacing
from scripts.validate_solution import validate_front
from test_baselines import instance, route
from truck_drone.algorithms import Individual as BaselineIndividual
from truck_drone.algorithms import dominates as baseline_dominates
from truck_drone.model import Evaluation, Problem
from truck_drone.prism.archive import ParetoArchive
from truck_drone.prism.individual import Individual


def evaluation(f, violation=0.0):
    return Evaluation(dict(makespan=f[0], energy=f[1]), violation, [] if violation == 0 else ["x"])


def member(f, violation=0.0):
    return Individual([], evaluation(f, violation), [])


class FeasibilityTests(unittest.TestCase):
    def small(self, n):
        data = instance()
        data["customers"] = data["customers"][:n]
        data["n_customers"] = n
        return data

    def test_every_customer_exactly_once(self):
        problem = Problem(self.small(2), 2)
        self.assertEqual(problem.simulate([route([0, 1, 2, 0])], schedule=True).errors, [])
        missing = problem.simulate([route([0, 1, 0])], schedule=True)
        self.assertIn("Customers must be served exactly once", missing.errors)
        twice = problem.simulate([route([0, 1, 2, 1, 0])], schedule=True)
        self.assertIn("Customers must be served exactly once", twice.errors)
        # Served once by the truck and once more by a drone.
        both = problem.simulate([route([0, 1, "F1", 0], {1: 2}), dict(route([0, 2, 0]), pair_id=2)],
                                schedule=True)
        self.assertIn("Customers must be served exactly once", both.errors)
        self.assertGreater(both.violation, 0)

    def test_capacity_violation_is_reported(self):
        data = self.small(2)
        data["truck_capacity"] = 3
        ev = Problem(data, 1).simulate([route([0, 1, 2, 0])], schedule=True)
        self.assertTrue(any(e.startswith("Truck capacity exceeded by 1") for e in ev.errors))
        self.assertAlmostEqual(ev.violation, 1 / 3)

    def test_battery_violation_is_reported(self):
        data = self.small(1)
        data["customers"][0].update(x=40.0)
        data["drone_params"].update(P0=.02)    # 80 minutes at about .02 = 1.6 > usable .9
        data["flexible_sites"] = [dict(id="F1", x=0.0, y=0.0)]
        ev = Problem(data, 1).simulate([route([0, "F1", 0], {0: 1})], schedule=True)
        self.assertTrue(any(e.startswith("Battery violation") for e in ev.errors))

    def test_tardiness_over_eps_is_infeasible(self):
        data = self.small(1)
        data["customers"][0].update(due_time=0, ready_time=0, x=60.0)
        problem = Problem(data, 1, eps_L=50)
        ev = problem.simulate([route([0, 1, 0])], schedule=True)
        self.assertEqual(ev.solution["tardiness"], 60)
        self.assertTrue(any(e.startswith("Tardiness") for e in ev.errors))
        self.assertAlmostEqual(ev.violation, 10 / 50)
        self.assertEqual(Problem(data, 1, eps_L=60).simulate([route([0, 1, 0])], schedule=True).errors, [])

    def test_forced_customer_by_truck_is_infeasible(self):
        problem = Problem(self.small(1), 1)
        self.assertEqual(problem.forced, set())       # variant A ignores the forced flags
        data = self.small(1)
        data["variant"] = "B_forced"
        ev = Problem(data, 1).simulate([route([0, 1, 0])], schedule=True)
        self.assertIn("Forced drone customer 1 visited by truck", ev.errors)

    def test_rendezvous_synchronisation(self):
        # Truck 0 -> F1 at speed 1, drone 0 -> 2 -> F1 at speed 1.
        data = self.small(2)
        data["customers"] = [data["customers"][1]]
        data["n_customers"] = 1
        data["flexible_sites"] = [dict(id="F1", x=1.0, y=0.0)]
        ev = Problem(data, 1).simulate([route([0, "F1", 0], {0: 2})], schedule=True)
        seg = ev.solution["routes"][0]["segments"][0]
        drone = 1 + 2 + 1 + 1                       # launch + out + service + back
        self.assertAlmostEqual(seg["truck_wait"], drone - 1)
        self.assertAlmostEqual(seg["hover_time"], 0)
        self.assertAlmostEqual(seg["arrive_time"], max(1, drone) + 1)   # + recovery
        # The truck cannot continue before the drone is back on board.
        self.assertAlmostEqual(ev.solution["makespan"], seg["arrive_time"] + 1)

    def test_stationary_charge_between_two_sorties(self):
        # Each sortie uses .02*15 + .001*2*15 + .02*15 = .63; the second needs a stop charge.
        data = self.small(2)
        for c in data["customers"]:
            c.update(x=15.0)
        data["drone_params"].update(P0=.02, hover_power=.02)
        data["flexible_sites"] = [dict(id="F1", x=0.0, y=0.0)]
        problem = Problem(data, 1)
        ev = problem.simulate([route([0, "F1", "F1", 0], {0: 1, 1: 2})], schedule=True)
        self.assertEqual(ev.errors, [])
        first, second = ev.solution["routes"][0]["segments"][:2]
        self.assertAlmostEqual(first["charge_time"], 0)
        self.assertAlmostEqual(second["battery_before"], 1 - .63)
        self.assertAlmostEqual(second["charge_amount"], .1 + .63 - .37)
        self.assertAlmostEqual(second["charge_time"], second["charge_amount"] / .05)
        for seg in ev.solution["routes"][0]["segments"]:
            self.assertGreaterEqual(seg["battery_after"], problem.p["battery_min"] - 1e-9)
        # Without the charge the same plan is a battery violation.
        plan = ev.solution["routes"]
        plan[0]["segments"][1].update(charge_time=0.0, charge_amount=0.0)
        self.assertTrue(any(e.startswith("Battery violation") for e in problem.simulate(plan).errors))


class ObjectiveTests(unittest.TestCase):
    def test_truck_only_objectives(self):
        data = instance()
        data["customers"] = data["customers"][:2]
        data["drone_params"]["truck_energy_rate"] = .5
        ev = Problem(data, 1).simulate([route([0, 1, 2, 0])], schedule=True)
        # Distance 1 + 1 + 2 = 4, service 1 + 1.
        self.assertAlmostEqual(ev.solution["makespan"], 6)
        self.assertAlmostEqual(ev.solution["energy"], 4 * .5)

    def test_energy_divides_drone_part_by_eta(self):
        data = instance()
        data["customers"] = data["customers"][:1]
        data["flexible_sites"] = [dict(id="F1", x=10., y=0.)]
        data["drone_params"]["truck_speed"] = .5
        data["drone_params"]["eta_c"] = .8
        ev = Problem(data, 1).simulate([route([0, "F1", 0], {0: 1})], schedule=True)
        drone = ev.solution["routes"][0]["segments"][0]["drone_energy"]
        self.assertAlmostEqual(drone, .116)
        self.assertAlmostEqual(ev.solution["energy"], 20 + drone / .8)

    def test_makespan_is_latest_return(self):
        data = instance()
        data["customers"] = data["customers"][:3]
        problem = Problem(data, 2)
        ev = problem.simulate([route([0, 1, 0]), dict(route([0, 2, 3, 0]), pair_id=2)], schedule=True)
        self.assertEqual(ev.errors, [])
        self.assertAlmostEqual(ev.solution["makespan"], max(1 + 1 + 1, 2 + 1 + 1 + 1 + 3))

    def test_real_instance_front_replays(self):
        """A PRISM-HGS front on real data passes the independent validator."""
        from truck_drone.prism import PrismHGS
        with open("instances/R101_B.json") as f:
            data = json.load(f)
        problem = Problem(data)
        archive = PrismHGS(problem, seed=3, generations=10 ** 9, time_limit=8).run()
        front = [m.result.solution for m in sorted(archive.members, key=lambda m: m.objectives)]
        self.assertTrue(front)
        errors, _ = validate_front(data, dict(pareto_front=front, n_pairs=problem.n_pairs))
        self.assertEqual(errors, [])


class DominanceTests(unittest.TestCase):
    def test_prism_dominance(self):
        self.assertTrue(member((1, 1)).dominates(member((1, 2))))
        self.assertTrue(member((1, 1)).dominates(member((2, 1))))
        self.assertFalse(member((1, 1)).dominates(member((1, 1))))
        self.assertFalse(member((1, 2)).dominates(member((2, 1))))

    def test_archive_keeps_only_feasible_nondominated(self):
        archive = ParetoArchive()
        self.assertFalse(archive.add(member((0, 0), violation=.5)))
        self.assertTrue(archive.add(member((3, 3))))
        self.assertTrue(archive.add(member((1, 5))))
        self.assertFalse(archive.add(member((4, 4))))      # dominated
        self.assertFalse(archive.add(member((3, 3))))      # duplicate
        self.assertTrue(archive.add(member((2, 2))))       # removes (3, 3)
        self.assertEqual(sorted(m.objectives for m in archive.members), [(1, 5), (2, 2)])

    def test_archive_random_matches_brute_force(self):
        rng = random.Random(7)
        archive = ParetoArchive()
        points = [(rng.randint(0, 30), rng.randint(0, 30)) for _ in range(300)]
        for p in points:
            archive.add(member(p))
        expected = sorted(set(map(tuple, filter_nondominated([list(p) for p in points]))))
        self.assertEqual(sorted(m.objectives for m in archive.members), expected)

    def test_baseline_constrained_dominance(self):
        a = BaselineIndividual(None, evaluation((9, 9), 0.0))
        b = BaselineIndividual(None, evaluation((1, 1), 0.1))
        self.assertTrue(baseline_dominates(a, b))           # feasible beats infeasible
        self.assertFalse(baseline_dominates(b, a))


class IndicatorTests(unittest.TestCase):
    def test_hypervolume_hand_computed(self):
        self.assertAlmostEqual(hypervolume_2d([[1, 3], [2, 2], [3, 1]], [4, 4]), 3 + 2 + 1)
        self.assertAlmostEqual(hypervolume_2d([[0, 0]], [1, 1]), 1)
        self.assertAlmostEqual(hypervolume_2d([[2, 2], [3, 3]], [4, 4]), 4)    # dominated point adds 0
        self.assertEqual(hypervolume_2d([[5, 0]], [4, 4]), 0.0)               # outside the box

    def test_hypervolume_monte_carlo(self):
        rng = random.Random(1)
        front = [[rng.random(), rng.random()] for _ in range(8)]
        exact = hypervolume_2d([list(p) for p in front], [1, 1])
        hits = 0
        for _ in range(40000):
            x, y = rng.random(), rng.random()
            hits += any(p[0] <= x and p[1] <= y for p in front)
        self.assertAlmostEqual(exact, hits / 40000, delta=.01)

    def test_igd_plus(self):
        reference = [[0, 1], [1, 0]]
        self.assertEqual(igd_plus(reference, reference), 0)
        # (1, 1) is 1 away from each reference point in the dominated direction only.
        self.assertAlmostEqual(igd_plus([[1, 1]], reference), 1)
        # A point better than the reference costs nothing in IGD+.
        self.assertEqual(igd_plus([[-1, -1]], reference), 0)
        self.assertEqual(igd_plus([], reference), math.inf)

    def test_epsilon_and_spacing(self):
        reference = [[0, 1], [1, 0]]
        self.assertAlmostEqual(epsilon_indicator([[0.5, 1.5], [1.5, 0.5]], reference), .5)
        self.assertAlmostEqual(spacing([[0, 2], [1, 1], [2, 0]]), 0)
        self.assertGreater(spacing([[0, 3], [1, 2], [3, 0]]), 0)


if __name__ == "__main__":
    unittest.main()
