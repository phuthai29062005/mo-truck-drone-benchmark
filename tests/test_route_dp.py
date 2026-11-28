"""Route DP labels, dominance, agreement with the simulator, and Outer Split.

Run: PYTHONPATH=. python -m unittest discover -s tests -p "test_route_dp.py" -v
"""

import json
import random
import unittest

from truck_drone.model import Problem
from truck_drone.prism.decoder import Decoder, FrontDecoder
from truck_drone.prism.population import Population
from truck_drone.prism.route_dp import Label, OuterSplit, RouteDP, insert_label


def label(clock, battery, energy, late):
    return Label(clock, battery, energy, late, None, [], 0)


class LabelTests(unittest.TestCase):
    def test_dominance(self):
        a = label(8, .9, 100, 0)
        self.assertTrue(a.dominates(label(10, .8, 120, 1)))
        self.assertFalse(a.dominates(label(7, .9, 100, 0)))      # leaves earlier
        self.assertFalse(a.dominates(label(10, .95, 120, 1)))    # more battery

    def test_insert_label(self):
        bucket = []
        self.assertTrue(insert_label(bucket, label(10, .5, 100, 0)))
        self.assertTrue(insert_label(bucket, label(8, .4, 120, 0)))      # trade-off, kept
        self.assertFalse(insert_label(bucket, label(11, .5, 100, 0)))    # dominated
        self.assertTrue(insert_label(bucket, label(7, .6, 90, 0)))       # dominates both
        self.assertEqual([(x.clock, x.energy) for x in bucket], [(7, 90)])


class AgreementTests(unittest.TestCase):
    def check(self, name, members=2):
        with open(f"instances/{name}.json") as f:
            problem = Problem(json.load(f))
        decoder = Decoder(problem)
        dp = RouteDP(problem, cache_size=0)
        population = Population(decoder, members, random.Random(1))
        blocks = [r for m in population.members for r in m.routes if r]
        for block in blocks:
            front = dp.solve(block)
            self.assertTrue(front)
            for T, E, L, (nodes, segments) in front:
                ev = problem.simulate([dict(pair_id=1, truck_route=nodes, segments=segments)], schedule=True)
                bad = [e for e in ev.errors if not e.startswith(("Customers must", "Tardiness"))]
                self.assertEqual(bad, [])
                self.assertAlmostEqual(ev.solution["makespan"], T, places=6)
                self.assertAlmostEqual(ev.solution["energy"], E, places=6)
                self.assertAlmostEqual(ev.solution["tardiness"], L, places=6)
                served = [s["drone_customer"] for s in segments if s["type"] == "drone"]
                served += [n for n in nodes if n in problem.customers]
                self.assertEqual(sorted(served), sorted(block))
            # The greedy plan is one of the DP's options, so the front covers it.
            greedy = problem.simulate([decoder.build_route(1, block)], schedule=True)
            g = greedy.solution
            if not [e for e in greedy.errors if not e.startswith(("Customers must", "Tardiness"))] \
                    and g["tardiness"] <= problem.eps_L:
                self.assertTrue(any(T <= g["makespan"] + 1e-6 and E <= g["energy"] + 1e-6 and
                                    L <= g["tardiness"] + 1e-6 for T, E, L, _ in front))

    def test_variant_a(self):
        self.check("R101_A")

    def test_variant_b_forced_customers(self):
        self.check("C101_B")


class OuterSplitTests(unittest.TestCase):
    def test_combine_hand_example(self):
        outer = OuterSplit(eps_L=5)
        r1 = [(10, 5, 0, "a"), (8, 7, 0, "b")]
        r2 = [(9, 4, 0, "c"), (6, 6, 4, "d")]
        result = {(T, E): picks for T, E, L, picks in outer.combine([r1, r2])}
        # (max T, sum E): aa (10, 9), ab... -> non-dominated: (10, 9) from (a, c),
        # (9, 11) from (b, c), (8, 13) from (b, d).
        self.assertEqual(sorted(result), [(8, 13), (9, 11), (10, 9)])
        self.assertEqual(result[(8, 13)], (1, 1))

    def test_eps_limits_total_tardiness(self):
        outer = OuterSplit(eps_L=5)
        r = [(5, 5, 3, "late"), (9, 9, 0, "ok")]
        result = outer.combine([r, r])
        self.assertTrue(all(L <= 5 for T, E, L, picks in result))
        self.assertNotIn((0, 0), [p for *_, p in result])     # both late = 6 > 5

    def test_front_decoder_individual_replays(self):
        with open("instances/R101_A.json") as f:
            problem = Problem(json.load(f))
        population = Population(Decoder(problem), 5, random.Random(1))
        start = next(m for m in population.members if m.is_feasible())
        decoder = FrontDecoder(problem, random.Random(0), pick="energy")
        child = decoder.decode_routes(start.routes)
        self.assertEqual(child.result.errors, [])
        self.assertLessEqual(child.objectives[1], start.objectives[1] + 1e-6)


if __name__ == "__main__":
    unittest.main()
