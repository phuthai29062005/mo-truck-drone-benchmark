#!/bin/bash
cd "$(dirname "$0")/.."
while pgrep -f "after_baselines.sh" > /dev/null; do sleep 10; done
PYTHONPATH=. python scripts/run_experiments.py --config config/experiment_v2.json --algorithms PRISM-HGS --out results/v2
