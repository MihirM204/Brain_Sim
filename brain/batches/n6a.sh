#!/usr/bin/env bash
# N6a (review 19 Nov 2026, 03:05): at HEAD, the unchanged tests with ONE setting put back; two runs side by side, 5 threads.
# Run 4 (motor thalamocortical 1.0) is skipped: HEAD has 2.0, the value before 2b7a51f, already.
# Run 3 puts TS_SCALE back to 0.2 (its value before 2b7a51f), not 1.0.
set -euo pipefail
REPO="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$REPO"; O=brain/results/diag
run() { BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/run_brain.py --test "$1" --threads 5 --no-figure "${@:3}" > "$O/N6a_$2.out" 2>&1; }
run sleep 1_PLoff --parallel-loops off & run sleep 2_LAT0006 --lat-w 0.006 & wait
run sleep 3_TS02 --ts-scale 0.2 & run acetylcholine 5_ctx2 --ctx-striatum-scale 2.0 & wait
run acetylcholine 6_noshared --no-shared-fanin
for f in 1_PLoff 2_LAT0006 3_TS02 5_ctx2 6_noshared; do
  echo "$f: $(grep -h 'N6a run option' $O/N6a_$f.out | head -1) | $(tr '\r' '\n' < $O/N6a_$f.out | grep -E '\] (sleep|acetylcholine) ' | sed 's/  */ /g' | cut -c1-260)"
done | tee "$O/N6a_results.txt"
