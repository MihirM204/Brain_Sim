#!/usr/bin/env bash
# N13 (review 20 Nov 2026, 12:15): base and k1 (with the cerebellar populations), then k1 + c1 .. c4; seeds 3 and 1 at 5 threads
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
while pgrep -f "probe_decision.py --scale 1.0 --dt 0.05 --seed 3 --brain-seed 3 --trials 32 --threads 5 --relay-drive" >/dev/null; do sleep 30; done
for spec in "base base none" "k1 k1 none" "k1c1 k1 c1" "k1c2 k1 c2" "k1c3 k1 c3" "k1c4 k1 c4"; do
  set -- $spec
  for sd in 3 1; do
    BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/diag_scripts/n11_scale.py --knob $2 --cb $3 --seed $sd \
      --name N13tmp_$1_seed$sd --threads 5 > $O/N13_$1_seed$sd.out 2>&1 &
  done; wait
  for sd in 3 1; do [ -f $O/N11_N13tmp_$1_seed$sd.json ] && mv $O/N11_N13tmp_$1_seed$sd.json $O/N13_$1_seed$sd.json; done
done
"$PY" brain/diag_scripts/n13_table.py
