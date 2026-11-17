#!/usr/bin/env bash
# Smoke test first (PLAN, "Failure mitigation", 17 Nov 2026): run the same command with 2 trials (and at most
# 2 contrasts) under a "_smoke" name, through to the end (final readout, files saved, exit 0); only then the
# real run. Run from the repo root with the venv active:
#
#   brain/smoke_then_run.sh python brain/run_task.py --trials 120 --name sd_full ...
#   brain/smoke_then_run.sh --dry-run python brain/bench_striatum.py --psychometric --trials 40 ...
#
# --dry-run prints both commands and runs nothing.
set -euo pipefail

dry=0
if [[ "${1:-}" == "--dry-run" ]]; then dry=1; shift; fi
[[ $# -ge 2 ]] || { echo "usage: $0 [--dry-run] python brain/<script>.py <args...>" >&2; exit 2; }

real=("$@")
smoke=()
skip=0
for ((i = 0; i < ${#real[@]}; i++)); do
  a="${real[$i]}"
  if ((skip)); then skip=0; continue; fi
  case "$a" in
    --trials) smoke+=(--trials 2); skip=1 ;;
    --name|--tag) smoke+=("$a" "${real[$((i + 1))]}_smoke"); skip=1 ;;
    --contrasts) c="${real[$((i + 1))]}"; smoke+=(--contrasts "$(echo "$c" | cut -d, -f1-2)"); skip=1 ;;
    --checkpoint|--resume) [[ "$a" == "--checkpoint" ]] && skip=1 ;;
    *) smoke+=("$a") ;;
  esac
done
# the smoke run never touches the real run's checkpoint
if [[ " ${real[*]} " == *" brain/run_task.py "* ]]; then smoke+=(--checkpoint none); fi
[[ " ${smoke[*]} " == *" --trials "* ]] || smoke+=(--trials 2)

echo "smoke: ${smoke[*]}"
echo "real:  ${real[*]}"
((dry)) && exit 0

log="brain/results/smoke_$(date +%Y%m%d_%H%M%S).log"
mkdir -p brain/results
if ! "${smoke[@]}" > "$log" 2>&1; then
  echo "SMOKE TEST FAILED (exit $?): the real run was not started; see $log" >&2
  tail -20 "$log" >&2
  exit 1
fi
echo "smoke test passed ($log); starting the real run"
exec "${real[@]}"
