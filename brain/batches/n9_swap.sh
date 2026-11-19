#!/usr/bin/env bash
# N9 input swap: the real pallidal / cerebellar input to the motor relay replaced by Poisson trains at the brain rate
set -uo pipefail
cd "$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; O=brain/results/diag
M="--extra-modules basal_ganglia,brainstem,cerebellum"
G0='L.basal_ganglia.gpi->L.thalamus:gpi_motor=0'; C0='L.cerebellum.deep_nuclear->L.thalamus:cerebellar_motor=0'
run(){ n=$1; shift; BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 "$PY" brain/diag_scripts/n9_volleys.py --name "$n" $M --threads 1 "$@" > $O/N9_$n.out 2>&1 & }
run base_inputs
run i_gpi_gen --scale "$G0" --gen thalamus:gpi_motor:60:59
run j_deep_gen --scale "$C0" --gen thalamus:cerebellar_motor:16:24.4
run k_both_gen --scale "$G0" --gen thalamus:gpi_motor:60:59 --scale "$C0" --gen thalamus:cerebellar_motor:16:24.4
wait
