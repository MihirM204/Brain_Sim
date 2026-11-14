cd ~/Documents/GitHub/brain-sim
source ~/neuro-env/bin/activate
export BRAIN_SCALE=1.0 BRAIN_LIVE=0
W=brain/results/bench/learn_s1_weights.npz
B="python brain/bench_striatum.py --psychometric"
N="--nmda 0.3 --ctx-w 0.75 --go-w 0.2"
$B --impose $W --tag _diag_all > brain/results/bench/diag_all.drv.log 2>&1 &
$B --impose $W --sens-only --tag _diag_sens > brain/results/bench/diag_sens.drv.log 2>&1
wait
$B $N --lateral 0.5 --tag _2c_l0.5 > brain/results/bench/l05.drv.log 2>&1 &
$B $N --lateral 2 --tag _2c_l2 > brain/results/bench/l2.drv.log 2>&1
wait
$B $N --lateral 1.5 --tag _2c_l1.5 > brain/results/bench/l15.drv.log 2>&1 &
$B $N --lateral 3 --tag _2c_l3 > brain/results/bench/l3.drv.log 2>&1
wait
