"""Run the unchanged NSALNS and capture a teaching trace of its real decisions."""

import copy
import inspect
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_solution import validate_front
from truck_drone.model import Problem
from truck_drone.nsalns import NSALNS


def main():
    destination = ROOT / "results" / "explain_nsalns_C101_A_s1"
    destination.mkdir(parents=True, exist_ok=True)
    instance = json.loads((ROOT / "instances" / "C101_A.json").read_text(encoding="utf-8"))
    problem = Problem(instance, eps_L=50.0)
    algorithm = NSALNS(problem, seed=1, time_limit=30.0, max_iterations=2000)
    assert not problem.preflight()
    source, start = inspect.getsourcelines(NSALNS.run)
    before_line = start + next(i for i, line in enumerate(source)
                               if "if new_eval.violation > 0 and" in line)
    after_line = start + next(i for i, line in enumerate(source)
                              if "for i in range(4):" in line)
    trace = []
    initial = {}
    pending = {}

    def capture(frame, event, arg):
        if frame.f_code is not NSALNS.run.__code__:
            return None
        if event != "line":
            return capture
        local = frame.f_locals
        if frame.f_lineno == before_line:
            if not initial:
                initial.update(encoding=copy.deepcopy(local["current"]),
                               evaluation=copy.deepcopy(local["current_eval"].solution),
                               violation=local["current_eval"].violation)
            pending.clear()
            pending.update(iteration=local["iterations"], operator=local["n"] + 1,
                           before=copy.deepcopy(local["current"]),
                           candidate=copy.deepcopy(local["candidate"]),
                           before_objectives=local["current_eval"].objectives,
                           candidate_objectives=local["new_eval"].objectives,
                           before_violation=local["current_eval"].violation,
                           candidate_violation=local["new_eval"].violation,
                           candidate_errors=list(local["new_eval"].errors),
                           weights_before=list(local["weights"]),
                           scores_before=list(local["scores"]))
        elif frame.f_lineno == after_line and pending:
            record = dict(pending)
            record.update(accepted=local["current"] is local["candidate"],
                          reward=local["scores"][local["n"]] - record["scores_before"][local["n"]],
                          archive_size=len(local["archive"]))
            record["changed_routes"] = [dict(pair_id=k + 1, before=a, candidate=b)
                                        for k, (a, b) in enumerate(zip(record.pop("before"),
                                                                       record.pop("candidate"))) if a != b]
            trace.append(record)
            pending.clear()
        return capture

    previous_trace = sys.gettrace()
    sys.settrace(capture)
    try:
        result = algorithm.run()
    finally:
        sys.settrace(previous_trace)
    result.update(instance="C101_A", algorithm="NSALNS", seed=1,
                  n_pairs=problem.n_pairs, eps_L=problem.eps_L,
                  time_limit=30.0, max_iterations=2000)
    errors, warnings = validate_front(instance, result)
    details = dict(initial=initial, iterations=trace,
                   validation=dict(errors=errors, warnings=warnings))
    for name, payload in (("result.json", result), ("trace.json", details)):
        (destination / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(dict(status=result["status"], runtime=result["runtime_seconds"],
                          iterations=result["iterations"], evaluations=result["n_evaluations"],
                          initial_objectives=[initial["evaluation"]["makespan"], initial["evaluation"]["energy"]],
                          initial_violation=initial["violation"],
                          front=[dict(id=s["id"], makespan=s["makespan"], energy=s["energy"],
                                      tardiness=s["tardiness"], sorties=s["n_drone_sorties"])
                                 for s in result["pareto_front"]],
                          weights=result["operator_weights"], validation_errors=errors), indent=2))


if __name__ == "__main__":
    main()
