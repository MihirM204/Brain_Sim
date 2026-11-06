"""
Layer 5 pyramidal cell (thick-tufted): the cortex's main output neuron.
Its apical tuft reaches layer 1, where it receives feedback from higher
areas and the thalamic matrix; its basal dendrites receive the local
column. Projects to brainstem, spinal cord, striatum, thalamus, pons.

Signature (Larkum et al. 1999; Mason & Larkman 1990):
- regular spiking with adaptation; an onset doublet under strong drive
- a large h-current sag
- a strong input to the distal tuft produces a dendritic Ca spike that
  drives a burst of somatic spikes - the mechanism by which the tuft
  (context) and the basal dendrites (input) are combined

Model: the pyramidal plan at L5 size (64 compartments): 800 um trunk with
enough Na for back-propagation, three tuft branches with a low-threshold
Ca current and dense h-current, four basal dendrites.

Caveat: the back-propagating spike reaches the tuft at about -34 mV,
which is a little too weak to lower the tuft's threshold for a coincident
input (true BAC firing); a tuft input on its own does fire the Ca spike.
"""
import numpy as np
from neuron import h

from brain.cells import pyramidal as P
from brain.testing import Test, Result, clamp, fmt


class Cell(P.Pyramidal):
    """Thick-tufted output pyramid with a dendritic Ca spike."""
    name = "l5_pyramidal"
    soma_diam = 25.0
    trunk_len, trunk_diam = 800.0, 4.0
    tuft_len, tuft_diam, n_tuft = 250.0, 2.0, 3
    basal_len, basal_diam, n_basal = 200.0, 1.5, 4
    g_na_dend, g_kdr_dend = 0.1, 0.05
    g_cal_dend = 0.0001
    g_ih_tuft = 0.002
    g_km = 0.002
    g_pas = 0.0002
    g_cal_tuft, cal_tuft_vhalf = 0.001, -20.0

    def build(self):
        super().build()
        for d in self.tuft:
            for seg in d:
                seg.cal.gcabar = self.g_cal_tuft
                seg.cal.vhalf = self.cal_tuft_vhalf


def _tuft_input(cell, weight, t0=500):
    stim = h.NetStim()
    stim.start, stim.number, stim.noise = t0, 1, 0
    for d in cell.tuft:
        syn = h.Exp2Syn(d(0.7))
        syn.tau1, syn.tau2, syn.e = 1, 10, 0
        nc = h.NetCon(stim, syn)
        nc.weight[0], nc.delay = weight, 0
        cell.attach(syn, nc)
    cell.attach(stim)


def t_ca_spike(cell):
    out, traces = [], []
    for w in (0.005, 0.02):
        c = type(cell)()
        _tuft_input(c, w)
        r = clamp(c, [], tstop=700, record=[("tuft", c.tuft[0](0.7))])
        s = r["spikes"][(r["spikes"] > 495) & (r["spikes"] < 600)]
        m = (r["t"] > 480) & (r["t"] < 620)
        peak = r["extra"]["tuft"][(r["t"] > 500) & (r["t"] < 560)].max()
        out.append((len(s), peak))
        traces += [(f"soma, tuft weight {w}", r["t"][m], r["v"][m]), (f"tuft, weight {w}", r["t"][m], r["extra"]["tuft"][m])]
    ok = out[0][0] <= 1 and out[1][0] >= 2 and out[1][1] > -10
    return Result(ok, f"weak tuft input: {out[0][0]} spike(s), tuft peak {fmt(out[0][1], ' mV')}; strong tuft input: {out[1][0]} spikes, dendritic Ca spike to {fmt(out[1][1], ' mV')}", traces)


TESTS = [
    Test("regular adapting firing", lambda c: P.t_regular_adapting(c, amp=0.5), "rest -80..-60 mV; 5-60 Hz at 0.5 nA; adaptation >= 1.3"),
    Test("h-current sag", lambda c: P.t_sag(c, amp=-0.5), "sag > 1 mV at -0.5 nA"),
    Test("dendritic Ca spike and burst", t_ca_spike, "weak tuft input <= 1 spike; strong input -> Ca spike above -10 mV and >= 2 spikes"),
    Test("rate follows drive", lambda c: P.t_drive(c, amps=(0.3, 0.6, 1.2)), "monotonic 0.3/0.6/1.2 nA, < 150 Hz"),
]
