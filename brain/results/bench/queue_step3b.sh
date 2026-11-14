#!/bin/bash
cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
learn() { python brain/bench_striatum.py --learning --threads 1 --parallel 3 --elig covariance --a-cov "$1" --stim-hz "$2" --tag "_3b_a$1_s$2" > "brain/results/bench/3b_a$1_s$2.drv.log" 2>&1; }
learn 0.08 9 & learn 0.08 12 & learn 0.08 16
wait
learn 0.1 9 & learn 0.1 12 & learn 0.1 16
wait
