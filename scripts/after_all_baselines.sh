#!/bin/bash
cd "$(dirname "$0")/.."
while pgrep -f "after_v2.sh" > /dev/null; do sleep 15; done
PYTHONPATH=. python scripts/run_experiments.py --config config/experiment_all.json --algorithms PRISM-HGS --out results/all112
