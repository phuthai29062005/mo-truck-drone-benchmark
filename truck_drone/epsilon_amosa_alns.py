"""Epsilon-AMOSA-ALNS adapted from Zhang, Pan and Gen (2026) to this benchmark."""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from heapq import nsmallest

from .encoding import Encoding
from .model import Evaluation
from .nsalns import dominates


@dataclass(frozen=True)
class Leg:
    """A consecutive truck segment with at most one simultaneous drone customer."""

    stop: int | str
    drone: int | None = None
    charge_fraction: float = 0.0


@dataclass(frozen=True)
class State:
    routes: tuple
    evaluation: Evaluation


def box_dominates(a, b):
    return a != b and all(x <= y for x, y in zip(a, b))


class EpsilonArchive:
    def __init__(self, widths):
        self.widths = widths
        self.cells = {}

    def add(self, state):
        evaluation = state.evaluation
        if evaluation.violation:
            return False
        point = tuple(x / w for x, w in zip(evaluation.objectives, self.widths))
        cell = tuple(map(math.floor, point))
        if any(box_dominates(other, cell) for other in self.cells):
            return False
        incumbent = self.cells.get(cell)
        if incumbent is not None:
            previous = incumbent.evaluation
            previous_distance = sum((x / w - i) ** 2 for x, w, i in
                                    zip(previous.objectives, self.widths, cell))
            distance = sum((x - i) ** 2 for x, i in zip(point, cell))
            if dominates(previous, evaluation):
                return False
            if not dominates(evaluation, previous) and previous_distance <= distance:
                return False
        for other in list(self.cells):
            if box_dominates(cell, other):
                del self.cells[other]
        self.cells[cell] = state
        return True


class EpsilonAMOSAALNS:
    def __init__(self, problem, seed, time_limit, max_iterations):
        self.problem = problem
        self.rng = random.Random(seed)
        self.time_limit = time_limit
        self.max_iterations = max_iterations
        self.evaluations = 0
        self.repair_evaluations = 0
        self.truck_min_per_unit = problem.p["detour_factor"] / problem.p["truck_speed"]
        self.sites = {
            c: (0, *nsmallest(2, problem.flex, key=lambda site: problem.dist[c, site]))
            for c in problem.ids if c in problem.eligible
        }

    @staticmethod
    def render(route, pair_id):
        nodes = [0]
        segments = []
        for leg in route:
            segment = {"type": "truck", "from": nodes[-1], "to": leg.stop}
            if leg.drone is not None:
                segment.update(type="drone", drone_customer=leg.drone,
                               charge_fraction=leg.charge_fraction)
            segments.append(segment)
            nodes.append(leg.stop)
        return dict(pair_id=pair_id, truck_route=nodes, segments=segments)

    def evaluate(self, routes):
        self.evaluations += 1
        evaluation = self.problem.simulate(
            [self.render(route, k) for k, route in enumerate(routes, 1)],
            schedule=True,
        )
        return State(routes, evaluation)

    def initial(self):
        encoding = Encoding(self.problem)
        genome = encoding.initial(self.rng, 0)
        evaluation = encoding.decode(genome)
        self.evaluations += 1
        routes = []
        for route in evaluation.solution["routes"]:
            legs = []
            for segment in route["segments"]:
                drone = segment.get("drone_customer")
                fraction = genome.charges[encoding.index[drone]] if drone is not None else 0.0
                legs.append(Leg(segment["to"], drone, fraction))
            routes.append(tuple(legs))
        return State(tuple(routes), evaluation)

    def destroy(self, state, operator):
        p = self.problem
        count = len(p.ids)
        size = self.rng.randint(min(2, count), min(count, 10, max(2, math.ceil(count * .12))))
        if operator == "random":
            selected = self.rng.sample(p.ids, size)
        elif operator == "related":
            pivot = self.rng.choice(p.ids)
            due = p.customers[pivot]["due_time"]
            selected = nsmallest(size, p.ids, key=lambda c: (
                p.dist[pivot, c] * self.truck_min_per_unit
                + .1 * abs(due - p.customers[c]["due_time"])
            ) * self.rng.uniform(.7, 1.3))
        else:
            penalties = {}
            for route in state.evaluation.solution["routes"]:
                for seg in route["segments"]:
                    customer = seg["to"]
                    if customer in p.customers:
                        c = p.customers[customer]
                        late = max(0.0, max(seg["arrive_time"], c["ready_time"]) - c["due_time"])
                        penalties[customer] = c.get("weight", 1.0) * late
                    if "drone_customer" in seg:
                        customer = seg["drone_customer"]
                        c = p.customers[customer]
                        start = p.flight(seg["from"], customer, seg["to"], seg["depart_time"])[3]
                        low_battery = max(0.0, p.p["battery_min"] - seg["battery_after"])
                        penalties[customer] = (c.get("weight", 1.0) * max(0.0, start - c["due_time"])
                                               + 100 * low_battery)
            selected = sorted(p.ids, key=lambda c: penalties[c] + self.rng.random(),
                              reverse=True)[:size]
        removed = set(selected)
        pending = set(removed)
        routes = []
        for route in state.routes:
            source = 0
            kept = []
            for leg in route:
                if leg.drone is not None and (leg.drone in removed or
                                               source in removed or leg.stop in removed):
                    pending.add(leg.drone)
                    leg = Leg(leg.stop)
                if leg.stop not in removed:
                    kept.append(leg)
                source = leg.stop
            # Drop stops no longer needed as rendezvous points after removal.
            routes.append(tuple(leg for h, leg in enumerate(kept[:-1])
                                if leg.stop in p.customers or leg.drone is not None
                                or kept[h + 1].drone is not None) + (kept[-1],))
        return routes, pending

    def insertions(self, route, customer, charge_fraction, drone_mode):
        """Yield local replacements, keeping all customers already on the route."""
        for i, leg in enumerate(route):
            end, old_drone, old_charge = leg.stop, leg.drone, leg.charge_fraction
            if not drone_mode:
                yield i, (Leg(customer), leg)
                if old_drone is not None:
                    yield i, (Leg(customer, old_drone, old_charge), Leg(end))
                continue
            if old_drone is None:
                yield i, (Leg(end, customer, charge_fraction),)
            source = route[i - 1].stop if i else 0
            for site in self.sites[customer]:
                if site != end or old_drone is not None:
                    yield i, (Leg(site, customer, charge_fraction), leg)
                if old_drone is None and site != source:
                    yield i, (Leg(site), Leg(end, customer, charge_fraction))
                if site != source and site != end:
                    yield i, (Leg(site), Leg(site, customer, charge_fraction), leg)

    def estimate_insertion(self, proposal, segments):
        """Shortlist edits using the existing route's departure time at the edit."""
        p = self.problem
        i, replacement = proposal
        old = segments[i]
        source = old["from"]
        clock = old["depart_time"] - old["charge_time"]
        tardiness = battery_excess = drone_energy = 0.0
        truck_dist = 0.0
        for j, leg in enumerate(replacement):
            distance = p.dist[source, leg.stop]
            truck_dist += distance
            if leg.drone is None:
                clock += self.truck_min_per_unit * distance
            else:
                energy, _, _, start, duration = p.flight(source, leg.drone, leg.stop, clock)
                c = p.customers[leg.drone]
                tardiness += c.get("weight", 1.0) * max(0.0, start - c["due_time"])
                drone_energy += energy
                battery_excess += max(0.0, energy - p.p["battery_max"] + p.p["battery_min"])
                clock += duration
            # The stop at the end of the edit is unchanged and belongs to the suffix.
            if j < len(replacement) - 1 and leg.stop in p.customers:
                c = p.customers[leg.stop]
                start = max(clock, c["ready_time"])
                tardiness += c.get("weight", 1.0) * max(0.0, start - c["due_time"])
                clock = start + c["service_time"]
            source = leg.stop
        extra_energy = (truck_dist - p.dist[old["from"], old["to"]]) * p.p["detour_factor"]
        extra_energy *= p.p.get("truck_energy_rate", 1.0)
        extra_energy += (drone_energy - old.get("drone_energy", 0.0)) / p.eta_c
        return battery_excess, tardiness, clock - old["arrive_time"], extra_energy

    def measure_route(self, route):
        self.repair_evaluations += 1
        evaluation = self.problem.simulate([self.render(route, 1)], schedule=True)
        tardiness = evaluation.solution["tardiness"]
        # A partial route carries the simulator's fleet-wide coverage penalty.
        # Recombine the route tardiness against the fleet-wide budget in repair.
        coverage = "Customers must be served exactly once" in evaluation.errors
        late = max(0.0, tardiness - self.problem.eps_L) / max(1.0, self.problem.eps_L)
        violation = max(0.0, evaluation.violation - coverage - late)
        return evaluation, violation

    def repair(self, routes, pending, time_weight, charge_fraction, deadline, scales):
        p = self.problem
        metrics = [self.measure_route(route) for route in routes]
        pending = sorted(pending, key=lambda c: (c not in p.forced, p.customers[c]["due_time"], c))
        for customer in pending:
            total_late = sum(entry.solution["tardiness"] for entry, _ in metrics)
            best_score = None
            chosen = None
            seen = set()
            modes = (True,) if customer in p.forced else (
                (False, True) if customer in p.eligible else (False,)
            )
            for k, route in enumerate(routes):
                if time.perf_counter() >= deadline:
                    return None
                if route in seen:
                    continue
                seen.add(route)
                old, old_violation = metrics[k]
                other_makespan = max((e.objectives[0] for i, (e, _) in enumerate(metrics) if i != k),
                                     default=0.0)
                remaining_late = total_late - old.solution["tardiness"]
                proposals = set()
                for drone_mode in modes:
                    edits = self.insertions(route, customer, charge_fraction, drone_mode)

                    def estimate(edit):
                        battery, late, time_delta, energy_delta = self.estimate_insertion(
                            edit, old.solution["routes"][0]["segments"]
                        )
                        return (battery, late, time_weight * time_delta / scales[0]
                                + (1 - time_weight) * energy_delta / scales[1])

                    for index, replacement in nsmallest(3, edits, key=estimate):
                        changed = route[:index] + replacement + route[index + 1:]
                        if changed in proposals:
                            continue
                        proposals.add(changed)
                        new, violation = self.measure_route(changed)
                        late = max(0.0, remaining_late + new.solution["tardiness"] - p.eps_L)
                        score = (violation - old_violation + late / max(1.0, p.eps_L),
                                 time_weight * max(other_makespan, new.objectives[0]) / scales[0]
                                 + (1 - time_weight) * (new.objectives[1] - old.objectives[1]) / scales[1],
                                 new.objectives[0])
                        if best_score is None or score < best_score:
                            best_score = score
                            chosen = (k, changed, (new, violation))
            if chosen is None:
                return None
            k, routes_for_pair, measurement = chosen
            routes[k], metrics[k] = routes_for_pair, measurement
        return tuple(routes)

    def accept(self, current, candidate, archive, temperature, scales):
        old, new = current.evaluation, candidate.evaluation
        if new.violation < old.violation:
            return candidate
        if new.violation:
            if not old.violation:
                return current
            delta = (new.violation - old.violation) / max(1.0, old.violation)
            return candidate if self.rng.random() < math.exp(-delta / temperature) else current

        # AMOSA uses dominance against both the current state and the archive.
        dominators = {s.evaluation.objectives: s for s in archive.cells.values()
                      if dominates(s.evaluation, new)}
        if dominates(old, new):
            dominators[old.objectives] = current
        if not dominators:
            return candidate

        def amount(point):
            return math.prod((a - b) / scale for a, b, scale
                             in zip(new.objectives, point, scales) if a != b)

        if dominates(new, old):
            closest = min(dominators, key=amount)
            probability = 1.0 / (1.0 + math.exp(-amount(closest)))
            return dominators[closest] if self.rng.random() < probability else candidate
        average = sum(map(amount, dominators)) / len(dominators)
        exp_term = math.exp(-average / temperature)
        return candidate if self.rng.random() < exp_term / (1 + exp_term) else current

    def run(self):
        started = time.perf_counter()
        deadline = started + self.time_limit
        current = self.initial()
        best = current.evaluation
        scales = tuple(max(1.0, x) for x in best.objectives)
        archive = EpsilonArchive(tuple(.01 * scale for scale in scales))
        archive.add(current)
        destroy_weights = dict.fromkeys(("random", "related", "worst"), 1.0)
        repair_weights = dict.fromkeys((.25, .75), 1.0)
        iterations = 0
        while self.problem.ids and time.perf_counter() < deadline:
            if self.max_iterations is not None and iterations >= self.max_iterations:
                break
            if self.max_iterations is None:
                progress = (time.perf_counter() - started) / self.time_limit
            else:
                progress = iterations / self.max_iterations
            temperature = .1 * .01 ** min(1.0, progress)
            destroy = self.rng.choices(tuple(destroy_weights), weights=destroy_weights.values())[0]
            repair = self.rng.choices(tuple(repair_weights), weights=repair_weights.values())[0]
            routes, pending = self.destroy(current, destroy)
            charge_fraction = self.rng.choice((0.0, 0.0, .5))
            repaired = self.repair(routes, pending, repair, charge_fraction, deadline, scales)
            if repaired is None:
                break
            iterations += 1
            candidate = self.evaluate(repaired)
            improved = candidate.evaluation.violation < best.violation
            if improved:
                best = candidate.evaluation
            next_state = self.accept(current, candidate, archive, temperature, scales)
            if archive.add(candidate):
                reward = 8.0
            elif improved:
                reward = 4.0
            else:
                reward = 2.0 if next_state is not current else .5
            destroy_weights[destroy] = .9 * destroy_weights[destroy] + .1 * reward
            repair_weights[repair] = .9 * repair_weights[repair] + .1 * reward
            current = next_state

        evaluations = sorted((state.evaluation for state in archive.cells.values()),
                             key=lambda e: e.objectives)
        front = [dict(id=i, **e.solution) for i, e in enumerate(evaluations, 1)]
        result = dict(status="ok" if front else "no_feasible_solution", pareto_front=front,
                      n_evaluations=self.evaluations, n_repair_evaluations=self.repair_evaluations,
                      iterations=iterations, runtime_seconds=time.perf_counter() - started)
        if not front:
            result.update(best_constraint_violation=best.violation, diagnostics=best.errors)
        return result


def optimize(problem, seed=1, time_limit=60.0, max_iterations=None):
    """Run under the same wall-clock budget and output contract as the baselines."""
    if not math.isfinite(time_limit) or time_limit < 0:
        raise ValueError("time_limit must be finite and nonnegative")
    errors = problem.preflight()
    if errors:
        return dict(status="infeasible_precheck", diagnostics=errors, pareto_front=[],
                    n_evaluations=0, n_repair_evaluations=0, runtime_seconds=0.0)
    return EpsilonAMOSAALNS(problem, seed, time_limit, max_iterations).run()
