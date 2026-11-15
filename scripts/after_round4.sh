#!/bin/bash
# Round 4 confirmation runs (PRISM-HGS v4 only; baselines reused).
export PYTHONPATH=.
python scripts/run_experiments.py --config config/experiment_v4.json --algorithms PRISM-HGS --out results/v4 > logs/prism_v4.log 2>&1
echo main-finished >> logs/round4_main.log
python scripts/run_experiments.py --config config/experiment_all_v4.json --algorithms PRISM-HGS --out results/all112_v4 > logs/prism_all112_v4.log 2>&1
echo all-finished >> logs/round4_main.log
