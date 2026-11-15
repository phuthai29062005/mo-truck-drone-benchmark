#!/bin/bash
# Round 4 dev comparison, part 2: seeds 4-6 for v3 and spread 0.1; spread 0.05 on seeds 1-6.
export PYTHONPATH=.
python scripts/run_experiments.py --config config/experiment.json --algorithms PRISM-HGS --instances R211_A RC208_A R112_A R206_B RC206_A R109_A C103_A RC103_A C102_B R202_B --seeds 4 5 6 --time 30 --workers 6 --prism-options '{}' --out results/dev5/v3
python scripts/run_experiments.py --config config/experiment.json --algorithms PRISM-HGS --instances R211_A RC208_A R112_A R206_B RC206_A R109_A C103_A RC103_A C102_B R202_B --seeds 4 5 6 --time 30 --workers 6 --prism-options '{"spread_rate": 0.1}' --out results/dev5/spread10
python scripts/run_experiments.py --config config/experiment.json --algorithms PRISM-HGS --instances R211_A RC208_A R112_A R206_B RC206_A R109_A C103_A RC103_A C102_B R202_B --seeds 1 2 3 4 5 6 --time 30 --workers 6 --prism-options '{"spread_rate": 0.05}' --out results/dev5/spread05
echo all-finished
