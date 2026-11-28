"""Round 4: min-max insertion used by the spread step.

Run: PYTHONPATH=. python -m unittest discover -s tests -p "test_spread.py" -v
"""

import json
import unittest

from truck_drone.model import Problem
from truck_drone.prism.alns import minmax_insert, route_end, tw_insert


def problem(name):
    with open(f"instances/{name}.json") as f:
        return Problem(json.load(f))


class MinmaxInsertTests(unittest.TestCase):
    def test_every_customer_once(self):
        p = problem("R211_A")
        ids = list(p.ids)
        routes = [ids[:50], ids[50:90], []]
        removed = ids[90:]
        minmax_insert(p, routes, removed, 10.0)
        self.assertEqual(sorted(i for r in routes for i in r), sorted(ids))

    def test_opens_idle_truck_to_cut_longest_end(self):
        p = problem("R211_A")
        ids = list(p.ids)
        long_route = ids[:60]
        removed = long_route[-10:]
        base = [long_route[:-10], ids[60:]]
        spread = [r.copy() for r in base] + [[]]
        minmax_insert(p, spread, removed, 10.0)
        packed = [r.copy() for r in base] + [[]]
        tw_insert(p, packed, removed, 10.0)
        self.assertTrue(spread[2])                 # the idle truck was used
        self.assertLessEqual(max(route_end(p, r) for r in spread if r),
                             max(route_end(p, r) for r in packed if r) + 1e-9)

    def test_route_end_hand_example(self):
        p = problem("R101_A")
        i = p.ids[0]
        c = p.customers[i]
        d = p.dist[0, i] * p.p["detour_factor"] / p.p["truck_speed"]
        expected = max(d, c["ready_time"]) + c["service_time"] + d
        self.assertAlmostEqual(route_end(p, [i]), expected)


if __name__ == "__main__":
    unittest.main()
