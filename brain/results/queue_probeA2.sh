#!/bin/bash
cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
run() { python brain/probe_sensory.py --n 20 --threads 1 --g-surround "$1" --g-col "$2" --surround-from "$3" --name "$4" > "brain/results/probe_sensory_$4.log" 2>&1; }
run 0 2.5 l23 gcol_s0_c2.5 &
run 0 4 l23 gcol_s0_c4 &
run 0 6 l23 gcol_s0_c6 &
run 2 2.5 l23 gcol_s2_c2.5 &
run 2 4 l23 gcol_s2_c4 &
run 2 6 l23 gcol_s2_c6 &
run 2 1.6 l23,l5 surr_l23l5_s2 &
wait
