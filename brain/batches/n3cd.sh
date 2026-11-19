#!/usr/bin/env bash
# N3c / N3d (review 19 Nov 2026, 05:45): seed-3 end weights, brain seed 3, 32 trials, dt 0.05, learning off, 5 threads each,
# ONE change each as a probe option: N3c motor thalamocortical gain 3.0; N3d cerebellar deep nuclei -> motor relay x1.5.
set -uo pipefail
MAIN="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$MAIN"; O=brain/results/diag
C=brain/results/ckpt/sd_full_tc2_s3_end.npz
common=(--scale 1.0 --dt 0.05 --seed 3 --brain-seed 3 --trials 32 --threads 5 --load-ckpt $C --relay-drive)
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py "${common[@]}" --tc 3.0 > $O/N3c_tc3.log 2>&1 &
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py "${common[@]}" --cb-relay 1.5 > $O/N3d_cb15.log 2>&1 &
wait
python3 brain/diag_scripts/readout_dprime.py $O/N3a_baseline.log $O/N3b_d1gpi2.log $O/N3c_tc3.log $O/N3d_cb15.log | tee $O/N3_dprime.txt
