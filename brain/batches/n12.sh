#!/usr/bin/env bash
# N12 (review 20 Nov 2026, 10:00): base + k1..k6, seeds 3 and 1 side by side at 5 threads, scale 1.0, dt 0.05
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
for k in base k1 k2 k3 k4 k5 k6; do
  for sd in 3 1; do
    BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/diag_scripts/n11_scale.py --knob $k --seed $sd \
      --name ${k}_seed$sd --threads 5 > $O/N12_${k}_seed$sd.out 2>&1 &
  done; wait
  for sd in 3 1; do [ -f $O/N11_${k}_seed$sd.json ] && mv $O/N11_${k}_seed$sd.json $O/N12_${k}_seed$sd.json; done
done
"$PY" brain/diag_scripts/n12_table.py
