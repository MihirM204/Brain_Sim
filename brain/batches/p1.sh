#!/usr/bin/env bash
# P1 (review 19 Nov 2026, 23:00): GPi -> motor relay x2 with deep nuclei -> motor relay x2; seed-3 end weights, brain seed 3,
# 32 trials, dt 0.05, learning off. P2 (P1 + D1 -> GPi x2) straight after only if P1 improves the distance but fails;
# not if the distance is <= 1.2.
set -uo pipefail
MAIN="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$MAIN"; O=brain/results/diag; T=${P_THREADS:-8}
COMMON="--scale 1.0 --dt 0.05 --seed 3 --brain-seed 3 --load-ckpt brain/results/ckpt/sd_full_tc2_s3_end.npz --modules full --trials 32 --relay-drive --threads $T"
BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py $COMMON --gpi-relay 2 --cb-relay 2 > $O/P1.log 2>&1
"$PY" brain/diag_scripts/readout_dprime.py $O/P1.log | tee $O/P1_summary.txt
d=$("$PY" - <<'PY'
import re; t = open("brain/results/diag/P1_summary.txt").read(); m = re.search(r"distance to 1.15 (-?[\d.]+) SD", t); print(m.group(1) if m else "nan")
PY
)
echo "P1 distance $d" | tee -a $O/P1_summary.txt
if "$PY" -c "import sys; d=float('$d'); sys.exit(0 if (d == d and 1.2 < d < 2.2) else 1)"; then
  echo "P1 improves (> 1.2) but does not reach 2.2: running P2" | tee -a $O/P1_summary.txt
  BRAIN_LIVE=0 caffeinate -i "$PY" brain/probe_decision.py $COMMON --gpi-relay 2 --cb-relay 2 --d1gpi 2 > $O/P2.log 2>&1
  "$PY" brain/diag_scripts/readout_dprime.py $O/P2.log | tee -a $O/P1_summary.txt
else
  echo "P2 not run (distance $d)" | tee -a $O/P1_summary.txt
fi
