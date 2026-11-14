#!/bin/bash
cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
run() { python brain/probe_sensory.py --n 20 --threads 1 --g-surround "$1" --g-col "$2" --surround-mode "$3" --name "$4" > "brain/results/probe_sensory_$4.log" 2>&1; }
run 4 4 own own_s4_c4 &
run 4 6 own own_s4_c6 &
run 4 8 own own_s4_c8 &
run 6 6 own own_s6_c6 &
run 4 6 add gcol_s4_c6 &
run 4 8 add gcol_s4_c8 &
wait
