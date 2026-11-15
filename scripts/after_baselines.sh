#!/bin/bash
# Wait for the baseline runner to finish, then run PRISM-HGS on the same config.
cd "$(dirname "$0")/.."
while pgrep -f "run_experiments.py --algorithms NSGA-II NSGA-III MOEA/D --out results/v1" > /dev/null; do sleep 10; done
PYTHONPATH=. python scripts/run_experiments.py --algorithms PRISM-HGS --out results/v1
