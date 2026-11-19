#!/usr/bin/env bash
# N7 (review 19 Nov 2026, 05:45): seed scatter of the acetylcholine and sleep tests. Unchanged tests, 4 s, dt 0.05,
# re-calibrated stimuli (+0.12 / -0.20 nA). HEAD (main): brain seeds 2, 3, 4. 38c62c0 (worktrees brain-sim-bisect and
# brain-sim-bisect2, local config seed): seeds 2, 3. Two runs side by side, 5 threads each.
set -uo pipefail
MAIN="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O="$MAIN/brain/results/diag"
prep_wt() {   # worktree, seed: 38c62c0 with scale 1, dt 0.05, the seed, re-calibrated stimuli
  (cd "$1" && git checkout -q -f 38c62c0 && (cd brain && "$HOME/neuro-env/bin/nrnivmodl" mod > /dev/null 2>&1) &&
   "$PY" -c "import json;p='brain/config.json';d=json.load(open(p));d['scale']=1.0;d['simulation']['dt']=0.05;d['simulation']['seed']=$2;json.dump(d,open(p,'w'),indent=2)" &&
   sed -i '' -e 's/ic.amp = tstop \/ 2, 1e9, 0.08$/ic.amp = tstop \/ 2, 1e9, 0.12/' -e 's/ic.amp = tstop \/ 2, 1e9, -0.15$/ic.amp = tstop \/ 2, 1e9, -0.20/' brain/run_brain.py)
}
head_run() { (cd "$MAIN" && BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/run_brain.py --test $1 --seed $2 --threads 5 --no-figure > "$O/N7_HEAD_$1_s$2.out" 2>&1); }
old_run() { (cd "$1" && BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/run_brain.py --test $2 --threads 5 --no-figure > "$O/N7_38c62c0_$2_s$3.out" 2>&1); }
prep_wt "$HOME/Documents/GitHub/brain-sim-bisect" 2
prep_wt "$HOME/Documents/GitHub/brain-sim-bisect2" 3
old_run "$HOME/Documents/GitHub/brain-sim-bisect" acetylcholine 2 & old_run "$HOME/Documents/GitHub/brain-sim-bisect2" acetylcholine 3 & wait
old_run "$HOME/Documents/GitHub/brain-sim-bisect" sleep 2 & old_run "$HOME/Documents/GitHub/brain-sim-bisect2" sleep 3 & wait
head_run acetylcholine 2 & head_run sleep 2 & wait
head_run acetylcholine 3 & head_run sleep 3 & wait
head_run acetylcholine 4 & head_run sleep 4 & wait
for f in "$O"/N7_*_s*.out; do
  echo "$(basename $f .out): $(tr '\r' '\n' < $f | grep -E '\] (sleep|acetylcholine) |Traceback' | sed 's/  */ /g' | cut -c1-240)"
done > "$O/N7_seeds_raw.txt"
cat "$O/N7_seeds_raw.txt"
