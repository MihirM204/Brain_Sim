"""
Purkinje cell: the sole output of the cerebellar cortex. Its huge flat
dendritic tree receives ~150,000 parallel fibres and one climbing fibre.

Signature (Llinas & Sugimori 1980; Raman & Bean 1999):
- fires "simple spikes" spontaneously at about 30-100 Hz, very regularly,
  driven by a resurgent/persistent Na current, with no synaptic input
- a climbing-fibre input produces a "complex spike": a dendritic Ca spike
  with a burst of 2-5 somatic spikelets, followed by a pause
- the simple-spike rate rises with input current up to about 200 Hz

Model (about 40 compartments): soma + axon initial segment with Na/K and
persistent Na; a dendritic tree with P-type-like Ca channels, Ca-activated
K, and a calcium pool. The climbing fibre is ~20 synapses spread over the
proximal dendrites.
"""
import numpy as np
from neuron import h

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, isi_cv, in_range, fmt


class Cell(base.Cell):
    """Spontaneous simple spikes; complex spike on climbing-fibre input."""
    name = "purkinje"
    kind = "I"
    seg_len = 40.0

    def build(self):
        soma = self.sec("soma", L=25, diam=25)
        ais = self.sec("ais", L=20, diam=1.5, parent=soma, loc=0.0, nseg=1)
        trunk = self.sec("trunk", L=120, diam=6.0, parent=soma, loc=1.0)
        self.secondary = [self.sec(f"sec{i}", L=100, diam=2.5, parent=trunk, loc=1.0) for i in range(4)]
        self.spiny = []
        for i, sd in enumerate(self.secondary):
            for j in range(2):
                self.spiny.append(self.sec(f"spiny{i}{j}", L=80, diam=1.2, parent=sd, loc=1.0))
        self.trunk, self.ais = trunk, ais
        self.dendrites = [trunk] + self.secondary + self.spiny

        # soma + AIS: very dense Na/K (these cells fire to 200+ Hz) and a
        # persistent Na drive for spontaneous simple spikes
        for s in (soma, ais):
            self.insert(s, "na", gnabar=0.8 if s is ais else 0.4)
            self.insert(s, "kdr", gkbar=0.6)
            self.insert(s, "nap", gnabar=0.002, vhalf=-58)
            self.insert(s, "km", gkbar=0.001, vhalf=-35, taumax=200)
            self.passive(s, g=0.0003, e=-65)
            s.ena, s.ek = 50, -85
        self.insert(soma, "cad", taur=20)
        self.insert(soma, "kca", gkbar=0.001, kd=0.001, tau=10)
        self.insert(soma, "cal", gcabar=0.0003, vhalf=-10)
        # dendrites: P-type-like Ca (high threshold, so simple spikes do not
        # set it off), Ca-activated K, some K
        for d in self.dendrites:
            self.passive(d, g=0.0002, e=-65)
            self.insert(d, "cal", gcabar=0.0003, vhalf=-10)
            self.insert(d, "cad", taur=40)
            self.insert(d, "kca", gkbar=0.002, kd=0.0008, tau=5)
            self.insert(d, "kdr", gkbar=0.01)
            self.insert(d, "km", gkbar=0.002, vhalf=-30, taumax=100)
            d.ek = -85

    def exc_targets(self):          # parallel fibres land on the spiny branches
        return [sp(0.5) for sp in self.spiny]

    def inh_targets(self):
        return [self.soma(0.5)]

    def climbing_fibre_targets(self):
        return [self.trunk(0.5), self.trunk(0.9)] + [sd(0.3) for sd in self.secondary]


def t_spontaneous(cell):
    r = clamp(cell, [], tstop=2000)
    f = rate(r["spikes"], 500, 2000)
    cv = isi_cv(r["spikes"], 500, 2000)
    ok = in_range(f, 30, 100) and in_range(cv, 0, 0.3)
    return Result(ok, f"simple spikes {fmt(f, ' Hz')}, ISI CV {fmt(cv)}", [("no input", r["t"][r["t"] < 1000], r["v"][r["t"] < 1000])])


def t_complex_spike(cell):
    stim = h.NetStim(); stim.start, stim.number, stim.noise = 600, 1, 0
    for seg in cell.climbing_fibre_targets():
        syn = h.Exp2Syn(seg); syn.tau1, syn.tau2, syn.e = 0.5, 5.0, 0
        nc = h.NetCon(stim, syn); nc.weight[0] = 0.1; nc.delay = 0
        cell.attach(syn, nc)
    cell.attach(stim)
    r = clamp(cell, [], tstop=900, record=[("dendrite", cell.trunk(0.9))])
    s = r["spikes"]
    burst = s[(s >= 600) & (s < 615)]
    after = s[(s >= 615) & (s < 700)]
    base_isi = 1000 / max(rate(s, 200, 600), 1)
    pause = (after[0] - burst[-1]) if len(burst) and len(after) else (100 if len(burst) else 0)
    dend_peak = r["extra"]["dendrite"][(r["t"] > 600) & (r["t"] < 620)].max()
    ok = len(burst) >= 2 and pause > 1.5 * base_isi and dend_peak > -30
    i0, i1 = np.searchsorted(r["t"], 550), np.searchsorted(r["t"], 750)
    return Result(ok, f"{len(burst)} spikelets in 15 ms, dendritic Ca spike to {fmt(dend_peak, ' mV')}, pause {fmt(pause, ' ms')} (normal interval {fmt(base_isi, ' ms')})",
                  [("soma", r["t"][i0:i1], r["v"][i0:i1]), ("dendrite", r["t"][i0:i1], r["extra"]["dendrite"][i0:i1])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.8, 2.0):
        c = type(cell)()
        r = clamp(c, [(400, 600, amp)], tstop=1100)
        rates.append(rate(r["spikes"], 450, 1000))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    base = rate(clamp(type(cell)(), [], tstop=1000)["spikes"], 500, 1000)
    ok = rates[0] > base and rates[1] > rates[0] and rates[1] < 300
    return Result(ok, f"spontaneous {fmt(base, ' Hz')}; 0.8 nA -> {fmt(rates[0], ' Hz')}; 2 nA -> {fmt(rates[1], ' Hz')}", traces)


TESTS = [
    Test("spontaneous simple spikes", t_spontaneous, "30-100 Hz, ISI CV < 0.3"),
    Test("complex spike", t_complex_spike, ">= 2 spikelets, dendritic Ca spike above -30 mV, pause > 1.5x normal interval"),
    Test("rate follows drive", t_drive, "monotonic, < 300 Hz"),
]
