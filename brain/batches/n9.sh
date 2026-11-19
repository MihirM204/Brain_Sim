#!/usr/bin/env bash
# N9 (review 20 Nov 2026, 01:45): one link at a time in the volley assembly (thalamus + motor_cortex + basal_ganglia + brainstem
# + cerebellum, one side), 6 s each, 1 thread each, MAXJ at once.
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag; MAXJ=${MAXJ:-5}
M="--extra-modules basal_ganglia,brainstem,cerebellum"
run(){ n=$1; shift; while [ "$(jobs -rp | wc -l)" -ge $MAXJ ]; do sleep 20; done
  BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 "$PY" brain/diag_scripts/n9_volleys.py --name "$n" $M --threads 1 "$@" > $O/N9_$n.out 2>&1 & }
run base_s2 --seed 2
run a_ret0.25 --scale "reticular->relay (GABA-A)|reticular|motor_relay=0.25" --scale "reticular->relay (GABA-B)|reticular|motor_relay=0.25"
run b_l6ret0 --scale "L.motor_cortex.l6->L.thalamus:l6_reticular=0"
run c_l6rel0 --scale "L.motor_cortex.l6->L.thalamus:l6_motor=0"
run d_tc1 --scale "L.thalamus.motor_relay->L.motor_cortex:thalamus=0.5"
run d_tc0 --scale "L.thalamus.motor_relay->L.motor_cortex:thalamus=0"
run e_relret0 --scale "relay->reticular|motor_relay|reticular=0"
run f_arousal1.1 --arousal 1.1
run g_rec0.5 --scale "l23->l5=0.5" --scale "l5->l5=0.5"
run h_callosal0 --scale "L.motor_cortex.l23->L.motor_cortex:callosal=0"
wait
