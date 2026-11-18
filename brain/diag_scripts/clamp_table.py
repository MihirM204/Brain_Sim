"""Brainstem alone: modulator levels in the second half for clamp steps (review 18 Nov 10:55 / 12:55)."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import progress  # noqa
from neuron import h
from brain.assembly import Brain

def level(groups, amp, tstop=4000.0):
    b = Brain(modules=["brainstem"], sides=("L",), tstop=tstop, threads=1, verbose=False)
    bs = b.region("M", "brainstem")
    cl = []
    for g in groups:
        for c in bs.pops[g].cells:
            ic = h.IClamp(c.soma(0.5)); ic.delay, ic.dur, ic.amp = tstop / 2, 1e9, amp; c.attach(ic); cl.append(ic)
    b.run(tstop, show=False)
    return {g: bs.mods[g].level for g in ("acetylcholine", "noradrenaline")}

from brain.regions.base import CONFIG
print(f"dt {CONFIG['simulation']['dt']}")
for amp in (0.08, 0.10, 0.12, 0.16):
    print(f"acetylcholine clamp {amp:+.2f} nA: acetylcholine level {level(['acetylcholine'], amp)['acetylcholine']:.2f}", flush=True)
for amp in (-0.15, -0.20, -0.30, -0.40):
    lv = level(["noradrenaline", "acetylcholine"], amp)
    print(f"noradrenaline+acetylcholine clamp {amp:+.2f} nA: NA {lv['noradrenaline']:.2f}, ACh {lv['acetylcholine']:.2f}, mean {np.mean(list(lv.values())):.2f}", flush=True)
