#!/usr/bin/env bash
# Watchdog for a long run (PLAN, "Failure mitigation", 17 Nov 2026). Runs the command under caffeinate with its
# output in LOG; if LOG gets no new line for STALL seconds (default 600) the run is killed and started again ONCE
# with --resume (run_task.py saves a checkpoint after every trial, so a hang costs one trial). Also warns when free
# disk space drops below 5 GB. Every event goes to LOG.watchdog. Run from the repo root with the venv active:
#
#   brain/watch_run.sh brain/results/sd_full.log python brain/run_task.py --trials 120 --name sd_full ...
set -euo pipefail

[[ $# -ge 3 ]] || { echo "usage: $0 LOG python brain/<script>.py <args...>" >&2; exit 2; }
log="$1"; shift
cmd=("$@")
stall="${STALL:-600}"
wlog="$log.watchdog"
mkdir -p "$(dirname "$log")"
note() { echo "$(date '+%Y-%m-%d %H:%M:%S')  $*" | tee -a "$wlog"; }

attempt=0
while true; do
  attempt=$((attempt + 1))
  run=("${cmd[@]}")
  if ((attempt > 1)); then
    [[ " ${run[*]} " == *" --resume "* ]] || run+=(--resume)
  fi
  note "attempt $attempt: ${run[*]}"
  caffeinate -i "${run[@]}" >> "$log" 2>&1 &
  pid=$!
  stalled=0
  while kill -0 "$pid" 2>/dev/null; do
    sleep 30
    age=$(( $(date +%s) - $(stat -f %m "$log") ))
    if ((age > stall)); then
      note "no new log line for ${age} s: killing pid $pid"
      pkill -P "$pid" 2>/dev/null || true
      kill "$pid" 2>/dev/null || true
      sleep 5
      kill -9 "$pid" 2>/dev/null || true
      stalled=1
      break
    fi
    free_gb=$(df -g . | awk 'NR==2 {print $4}')
    if ((free_gb < 5)); then note "WARNING: only ${free_gb} GB free on disk"; fi
  done
  if ((stalled == 0)); then
    set +e; wait "$pid"; rc=$?; set -e
    note "run ended, exit $rc"
    exit "$rc"
  fi
  if ((attempt >= 2)); then
    note "stalled again after a resume: giving up (see $log)"
    exit 3
  fi
done
