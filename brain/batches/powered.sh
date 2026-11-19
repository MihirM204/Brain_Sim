#!/usr/bin/env bash
# The re-powered acetylcholine and sleep tests (review 19 Nov 2026, 12:30), after a 2 s smoke of each (1 s leaves the first half empty: its window starts at 500 ms). dt 0.05, 5 threads each.
set -uo pipefail
MAIN="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$MAIN"; O=brain/results/diag
for t in acetylcholine sleep; do
  BRAIN_POWERED_MS=2000 BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 "$PY" brain/run_brain.py --test $t --powered --threads 5 --no-figure > $O/powered_smoke_$t.out 2>&1 &
done; wait
for t in acetylcholine sleep; do
  if grep -q Traceback $O/powered_smoke_$t.out || ! grep -q "(powered:" $O/powered_smoke_$t.out; then echo "powered smoke $t FAILED"; tail -5 $O/powered_smoke_$t.out; exit 1; fi
done
cp brain/results/brain_acetylcholine_powered.txt $O/powered_smoke_acetylcholine.txt; cp brain/results/brain_sleep_powered.txt $O/powered_smoke_sleep.txt
for t in acetylcholine sleep; do
  BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/run_brain.py --test $t --powered --threads 5 --no-figure > $O/powered_$t.out 2>&1 &
done; wait
cat brain/results/brain_acetylcholine_powered.txt brain/results/brain_sleep_powered.txt
