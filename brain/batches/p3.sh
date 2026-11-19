#!/usr/bin/env bash
# The whole-brain probe of the link N9 names (review 20 Nov 2026, 01:45): deep nuclei -> motor relay x0.5; N3 setting otherwise.
# Judged on the spread: SD of the log ratio <= 0.14 with the ratio not lower than 1.38.
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py --scale 1.0 --dt 0.05 --seed 3 --brain-seed 3 --trials 32 --threads ${P_THREADS:-8} \
  --load-ckpt brain/results/ckpt/sd_full_tc2_s3_end.npz --relay-drive --cb-relay 0.5 > $O/P3_cb0.5.log 2>&1
"$PY" brain/diag_scripts/readout_dprime.py $O/P3_cb0.5.log | tee $O/P3_summary.txt
