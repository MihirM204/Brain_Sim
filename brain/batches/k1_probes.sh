#!/usr/bin/env bash
# Review 20 Nov 2026, 12:15, step 1: naive-weight read-out probes, baseline and k1 (surround 4 in the three areas), side by side
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
C="--scale 1.0 --dt 0.05 --seed 3 --brain-seed 3 --trials 32 --threads 5 --relay-drive"
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py $C > $O/K1_naive_base.log 2>&1 &
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py $C --surround3 4.0 > $O/K1_naive_k1.log 2>&1 &
wait
"$PY" brain/diag_scripts/readout_dprime.py $O/K1_naive_base.log $O/K1_naive_k1.log | tee $O/K1_summary.txt
