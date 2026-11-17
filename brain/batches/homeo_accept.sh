#!/usr/bin/env bash
# Homeostasis acceptance on the replay bench (review 17 Nov 2026, 00:55): start from three wrong settings
# (cortex -> MSN 0.6, 0.875, 1.25) and from cortical input at 85% / 115%; after settling every one must meet the
# gate list at c = 0, and the nominal one at c = 0.4 (>= 75%) and c = 0.8 (>= 90%). Full-brain recording with
# the motor thalamocortical scale 1.0. 7 sessions, 1 thread each. Run from anywhere; --dry-run prints only.
set -euo pipefail
REPO="$HOME/Documents/GitHub/brain-sim"
PY="$HOME/neuro-env/bin/python"
REC="$REPO/brain/results/diag/rec_full_tc1.npz"
OUT="$REPO/brain/results/bench"
dry=0; [[ "${1:-}" == "--dry-run" ]] && dry=1
[[ -f "$REC" ]] || { echo "missing $REC" >&2; exit 1; }
common=(--scale 1.0 --psychometric --trials 40 --iti 600 --replay "$REC" --homeo on --homeo-settle 40 --parallel 1 --threads 1)
jobs=(
  "_ha_c0.6:--ctx-w 0.6 --contrasts 0"
  "_ha_c0.875:--ctx-w 0.875 --contrasts 0"
  "_ha_c1.25:--ctx-w 1.25 --contrasts 0"
  "_ha_g0.85:--ctx-w 0.875 --cortex-gain 0.85 --contrasts 0"
  "_ha_g1.15:--ctx-w 0.875 --cortex-gain 1.15 --contrasts 0"
  "_ha_nom04:--ctx-w 0.875 --contrasts 0.4"
  "_ha_nom08:--ctx-w 0.875 --contrasts 0.8"
)
cd "$REPO"
for j in "${jobs[@]}"; do
  tag="${j%%:*}"; read -r -a extra <<< "${j#*:}"
  cmd=("$PY" "$REPO/brain/bench_striatum.py" "${common[@]}" "${extra[@]}" --tag "$tag")
  if ((dry)); then echo "${cmd[*]}  > $OUT/ha${tag}.out"; continue; fi
  BRAIN_LIVE=0 nohup caffeinate -i "${cmd[@]}" > "$OUT/ha${tag}.out" 2>&1 < /dev/null &
  disown
done
((dry)) || echo "started ${#jobs[@]} sessions $(date)"
