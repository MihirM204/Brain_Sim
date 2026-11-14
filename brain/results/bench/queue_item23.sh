#!/bin/bash
cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
learn() { python brain/bench_striatum.py --learning --threads 1 --parallel 3 --elig covariance --a-cov 0.08 --sens-from "brain/results/probe_sensory_$1.json" --tag "_4_$1" > "brain/results/bench/4_$1.drv.log" 2>&1; }
learn gcol_s4_c8_prof &
learn nogo_s4_c8_prof &
python brain/run_all.py --scale 1.0 --threads 4 > brain/results/regress_full.drv.log 2>&1 &
wait
