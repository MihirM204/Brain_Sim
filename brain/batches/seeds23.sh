#!/usr/bin/env bash
# T5 (review 18 Nov 2026, 13:25): S-D seeds 2 then 3, fresh and naive, the seed-1 setting, dt 0.05, 10 threads, live feed,
# pass-at-80 else 120, checkpoints, early warning, watchdog. A 2-trial smoke before each.
set -euo pipefail
REPO="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$REPO"
for s in 2 3; do
  n="sd_full_tc2_s$s"
  echo "== seed $s smoke $(date)"
  caffeinate -i "$PY" brain/run_task.py --scale 1.0 --dt 0.05 --seed $s --modules full --trials 2 --threads 10 --no-figure \
    --name ${n}_smoke --checkpoint none > brain/results/${n}_smoke.log 2>&1 || true
  if grep -q "Traceback" brain/results/${n}_smoke.log || ! grep -q "${n}_smoke: " brain/results/${n}_smoke.log; then
    echo "seed $s smoke failed" >&2; exit 1
  fi
  echo "== seed $s run $(date)"
  brain/watch_run.sh brain/results/$n.log "$PY" brain/run_task.py --scale 1.0 --dt 0.05 --seed $s --modules full --trials 120 \
    --threads 10 --no-figure --name $n || true
  echo "== seed $s ended $(date)"
done
