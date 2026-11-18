#!/usr/bin/env bash
# N1 (review 18 Nov 2026, 22:10): one bisection point for the acetylcholine and sleep tests.
# Checks out COMMIT in the throwaway worktree ../brain-sim-bisect (local edits there only: scale 1.0, dt 0.05, and from
# 38c62c0 on the re-calibrated stimuli +0.12 / -0.20 nA), recompiles the mechanisms, runs both tests side by side
# (5 threads each) and appends one line per commit to brain/results/diag/N1_bisect.txt on main.
#   brain/diag_scripts/bisect_point.sh <commit>
set -euo pipefail
c="$1"
MAIN="$HOME/Documents/GitHub/brain-sim"; WT="$HOME/Documents/GitHub/brain-sim-bisect"; PY="$HOME/neuro-env/bin/python"
OUT="$MAIN/brain/results/diag"; LOG="$OUT/N1_bisect.txt"
cd "$WT"
git checkout -q -f "$c"
(cd brain && "$HOME/neuro-env/bin/nrnivmodl" mod > /dev/null 2>&1)
"$HOME/neuro-env/bin/python" - <<'EOF'
import json
p = "brain/config.json"; d = json.load(open(p)); d["scale"] = 1.0; d["simulation"]["dt"] = 0.05
json.dump(d, open(p, "w"), indent=2)
EOF
stim="original +0.08 / -0.15"
if git merge-base --is-ancestor 38c62c0 HEAD; then
  sed -i '' -e 's/ic.amp = tstop \/ 2, 1e9, 0.08$/ic.amp = tstop \/ 2, 1e9, 0.12/' \
            -e 's/ic.amp = tstop \/ 2, 1e9, -0.15$/ic.amp = tstop \/ 2, 1e9, -0.20/' brain/run_brain.py
  stim="re-calibrated +0.12 / -0.20"
fi
amps=$(grep -o "ic.amp = tstop / 2, 1e9, -\?[0-9.]*" brain/run_brain.py | awk '{print $NF}' | tr '\n' ' ')
for t in acetylcholine sleep; do
  BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/run_brain.py --test $t --threads 5 --no-figure \
    > "$OUT/N1_${c}_$t.out" 2>&1 &
done
wait
a=$(tr '\r' '\n' < "$OUT/N1_${c}_acetylcholine.out" | grep -E "\] acetylcholine " | sed 's/  */ /g' | cut -c1-200)
s=$(tr '\r' '\n' < "$OUT/N1_${c}_sleep.out" | grep -E "\] sleep " | sed 's/  */ /g' | cut -c1-260)
echo "$c ($(git log -1 --format=%cd --date=format:'%d %b %H:%M')) stimulus $stim [amps in file: $amps] | ACh: $a | SLEEP: $s" >> "$LOG"
tail -1 "$LOG"
