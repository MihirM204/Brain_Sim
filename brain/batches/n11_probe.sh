#!/usr/bin/env bash
# N11 reading "anything else" (review 07:50): the 32-trial read-out probe with NAIVE weights at scale 2.0 only; brain seed 3, 10 threads
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py --scale 2.0 --dt 0.05 --seed 3 --brain-seed 3 --trials 32 --threads 10 \
  --relay-drive > $O/N11_naive_s2.log 2>&1
"$PY" brain/diag_scripts/readout_dprime.py $O/N11_naive_s2.log | tee $O/N11_naive_summary.txt
