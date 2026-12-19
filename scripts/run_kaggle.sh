#!/usr/bin/env bash
# Usage: bash scripts/run_kaggle.sh [output directory] [seconds per seed] [CPU workers]
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
out="${1:-/kaggle/working/eps_amosa_60s}"
budget="${2:-60}"
workers="${3:-$(nproc)}"
config="$root/config/experiment_all_v4.json"

python -u "$root/scripts/run_experiments.py" \
  --config "$config" --algorithms EPS-AMOSA-ALNS \
  --time "$budget" --workers "$workers" --out "$out"

python -u "$root/scripts/summarize_hv_csv.py" "$out" \
  --config "$config" --time "$budget" --out "$out/hv_summary.csv"
