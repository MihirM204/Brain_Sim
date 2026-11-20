#!/usr/bin/env bash
# N11 (review 20 Nov 2026, 07:50): scale 1.0 (seeds 3, 1) and 2.0 (seeds 3, 1) side by side at 5 threads, then 4.0 (seed 3) at 10
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
run(){ sc=$1; sd=$2; th=$3; BRAIN_SCALE=$sc BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/diag_scripts/n11_scale.py --seed $sd \
        --name s${sc}_seed$sd --threads $th > $O/N11_s${sc}_seed$sd.out 2>&1; }
run 1.0 3 5 & run 1.0 1 5 & wait
run 2.0 3 5 & run 2.0 1 5 & wait
run 4.0 3 10
"$PY" brain/diag_scripts/n11_table.py
