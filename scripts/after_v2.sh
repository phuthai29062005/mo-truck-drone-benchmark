#!/bin/bash
cd "$(dirname "$0")/.."
while pgrep -f "after_v1.sh" > /dev/null; do sleep 10; done
PYTHONPATH=. python scripts/run_experiments.py --config config/experiment_all.json --algorithms NSGA-II NSGA-III MOEA/D --out results/all112
