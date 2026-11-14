#!/bin/bash
cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
python brain/run_all.py --scale 1.0 --only msn basal_ganglia basal_ganglia-thalamus > brain/results/bench/regress_step2.drv.log 2>&1
psy() { python brain/bench_striatum.py --psychometric --iti 600 --stim-hz "$1" --tag "_2d_s$1" > "brain/results/bench/2d_s$1.drv.log" 2>&1; }
psy 9 & psy 12; wait
psy 16 & psy 20; wait
