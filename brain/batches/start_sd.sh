#!/usr/bin/env bash
# S-D start (review 17 Nov 2026, 21:10): run AFTER the passing setting is written into the model and committed
# (basal_ganglia.PARALLEL_LOOPS, LAT_W, TS_SCALE; motor thalamocortical scale in the connectome).
# 1. the tests the change touches: basal_ganglia region, basal_ganglia-thalamus and motor-loops loops (dt 0.025, the
#    tests' own time step); any FAIL stops here
# 2. a 2-trial smoke run of the exact S-D command (checkpoint off)
# 3. S-D under the watchdog: full one-sided brain, 120 trials from naive weights, dt 0.05, 10 threads, live feed on,
#    pass-at-80, per-trial checkpoint (resume on a stall), early warning at 20 / 40
# Run from anywhere; --dry-run prints the commands.
set -euo pipefail
REPO="$HOME/Documents/GitHub/brain-sim"
PY="$HOME/neuro-env/bin/python"
dry=0; [[ "${1:-}" == "--dry-run" ]] && dry=1
cd "$REPO"
tests=("$PY" brain/run_all.py --scale 1.0 --only basal_ganglia basal_ganglia-thalamus motor-loops cortex-thalamus)
sd=("$PY" brain/run_task.py --scale 1.0 --dt 0.05 --modules full --trials 120 --threads 10 --no-figure --name sd_full_tc2)
smoke=("$PY" brain/run_task.py --scale 1.0 --dt 0.05 --modules full --trials 2 --threads 10 --no-figure --name sd_full_tc2_smoke --checkpoint none)
if ((dry)); then
  printf '%s\n' "${tests[*]}" "${smoke[*]}" "brain/watch_run.sh brain/results/sd_full.log ${sd[*]}"
  exit 0
fi
[[ -z "$(git status --porcelain -- brain/regions brain/connectome.py brain/assembly.py brain/plasticity.py brain/world.py)" ]] \
  || { echo "model files have uncommitted changes: commit the setting first" >&2; exit 1; }
echo "== tests $(date)"
caffeinate -i "${tests[@]}" > brain/results/sd_pretests.log 2>&1 || true
if grep -qE " (FAIL|ERROR) " brain/results/sd_pretests.log; then
  echo "a test failed: S-D not started (brain/results/sd_pretests.log)" >&2
  grep -E " (FAIL|ERROR) " brain/results/sd_pretests.log >&2
  exit 1
fi
echo "== smoke $(date)"
caffeinate -i "${smoke[@]}" > brain/results/sd_smoke.log 2>&1 || true
# a 2-trial learning run always fails its learning tests (exit 1): the smoke test is that it ran to its summary line
if grep -q "Traceback" brain/results/sd_smoke.log || ! grep -q "sd_full_tc2_smoke: " brain/results/sd_smoke.log; then
  echo "smoke failed (brain/results/sd_smoke.log)" >&2; exit 1
fi
echo "== S-D $(date)"
exec brain/watch_run.sh brain/results/sd_full_tc2.log "${sd[@]}"
