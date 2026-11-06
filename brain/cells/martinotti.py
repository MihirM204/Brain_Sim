"""
Martinotti cell (somatostatin, low-threshold spiking interneuron): the
cortex's dendrite-targeting inhibitor. Its axon climbs to layer 1 and
inhibits the apical tufts of pyramidal cells; it is recruited by
repetitive pyramidal firing (strongly facilitating synapses), so it acts
as a brake on sustained activity and on dendritic Ca spikes.

Signature (Kawaguchi & Kubota 1997; Goldberg et al. 2004):
- adapting firing from a depolarised rest; high input resistance
- a low-threshold (T-type Ca) rebound burst after hyperpolarisation,
  which is what "low-threshold spiking" refers to
- broader spikes than basket cells, slower maximum rate

Model: Traub-type Na/K at a lower density, a small T current in soma and
dendrites, M-current and SK for adaptation.
"""
import numpy as np

from brain.cells import base
from brain.cells.relay import _first_burst
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Adapting, low-threshold-spiking dendrite-targeting interneuron."""
    name = "martinotti"
    kind = "I"

    def build(self):
        soma = self.sec("soma", L=14, diam=14)
        self.dends = [self.sec(f"dend{i}", L=150, diam=1.0, parent=soma, loc=1.0) for i in range(3)]
        self.insert(soma, "hh2", gnabar=0.1, gkbar=0.03, vtraub=-55)
        self.insert(soma, "it", gcabar=0.001, shift=2)
        self.insert(soma, "ih", ghbar=0.0001)
        self.insert(soma, "km", gkbar=0.001, vhalf=-35, taumax=300)
        self.insert(soma, "cal", gcabar=0.0003, vhalf=-10)
        self.insert(soma, "cad", taur=50, depth=2.0)
        self.insert(soma, "kca", gkbar=0.003, kd=0.002, tau=30)
        self.passive(soma, g=0.0001, e=-65)
        soma.ena, soma.ek = 50, -90
        for d in self.dends:
            self.passive(d, g=0.0001, e=-65)
            self.insert(d, "it", gcabar=0.001, shift=2)
            self.insert(d, "ih", ghbar=0.0001)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]

    def inh_targets(self):
        return [self.soma(0.5)]


def t_adapting(cell):
    r = clamp(cell, [(400, 800, 0.1)], tstop=1300)
    rest = np.median(r["v"][(r["t"] > 200) & (r["t"] < 400)])
    s = r["spikes"][(r["spikes"] > 400) & (r["spikes"] < 1200)]
    if len(s) < 4:
        return Result(False, f"rest {fmt(rest, ' mV')}; only {len(s)} spikes at 0.1 nA", [("+0.1 nA", r["t"], r["v"])])
    isi = np.diff(s)
    adapt = isi[-2:].mean() / isi[0]
    f = rate(r["spikes"], 500, 1200)
    ok = in_range(rest, -75, -58) and in_range(f, 5, 60) and adapt >= 1.3
    return Result(ok, f"rest {fmt(rest, ' mV')}; 0.1 nA -> {fmt(f, ' Hz')}, adaptation {fmt(adapt)}",
                  [("+0.1 nA", r["t"], r["v"])])


def t_rebound(cell):
    r = clamp(cell, [(400, 300, -0.15)], tstop=1100)
    n, isi = _first_burst(r["spikes"], 700, win=80)
    ok = n >= 2 and isi < 10
    return Result(ok, f"rebound burst of {n} spikes (interval {fmt(isi, ' ms')}) after -0.15 nA",
                  [("-0.15 nA for 300 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.1, 0.2, 0.4):
        c = type(cell)()
        r = clamp(c, [(400, 800, amp)], tstop=1300)
        rates.append(rate(r["spikes"], 500, 1200))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[2] > rates[1] > rates[0] > 0 and rates[2] < 250
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.1, 0.2, 0.4), rates)), traces)


TESTS = [
    Test("adapting firing", t_adapting, "rest -75..-58 mV; 5-60 Hz at 0.1 nA; adaptation >= 1.3"),
    Test("low-threshold rebound burst", t_rebound, ">= 2 spikes < 10 ms apart on release from -0.15 nA"),
    Test("rate follows drive", t_drive, "monotonic 0.1/0.2/0.4 nA, < 250 Hz"),
]
