#!/usr/bin/env bash
# N3e / N3f (review 19 Nov 2026, 15:05): motor cortex g_compete 4.0 and 8.0, with the baseline (2.0) re-run alongside so that the
# rest-window split counts compare (N3a predates that measurement). Seed-3 end weights, brain seed 3, 32 trials, dt 0.05,
# learning off; all three side by side at 3 threads each (comparable among themselves). Then N4.
set -uo pipefail
MAIN="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$MAIN"; O=brain/results/diag
C=brain/results/ckpt/sd_full_tc2_s3_end.npz
common=(--scale 1.0 --dt 0.05 --seed 3 --brain-seed 3 --trials 32 --threads 3 --load-ckpt $C --relay-drive)
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py "${common[@]}" > $O/N3_base3thr.log 2>&1 &
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py "${common[@]}" --compete 4.0 > $O/N3e_compete4.log 2>&1 &
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py "${common[@]}" --compete 8.0 > $O/N3f_compete8.log 2>&1 &
wait
{
python3 brain/diag_scripts/readout_dprime.py $O/N3_base3thr.log $O/N3e_compete4.log $O/N3f_compete8.log
for f in N3_base3thr N3e_compete4 N3f_compete8; do
  echo "== $f"
  tr '\r' '\n' < $O/$f.log | grep -E "rest windows|wrong actions|motor readout|gate acceptance|populations out of range|basket->l5 \(own channel\)" | cut -c1-220
done
} | tee $O/N3ef_summary.txt
"$HOME/Documents/GitHub/brain-sim-onesided/brain/batches/n4.sh" > $O/N4_batch.out 2>&1
