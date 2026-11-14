#!/bin/bash
cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
learn() { python brain/bench_striatum.py --learning --threads 1 --parallel 3 --elig "$1" --stim-hz "$2" --tag "_3_$1_s$2" > "brain/results/bench/3_$1_s$2.drv.log" 2>&1; }
learn pairing 9 & learn covariance 9 & learn pairing 12 & learn covariance 12
wait
