"""
Layer 4 spiny stellate cell: the cortex's thalamic-input neuron. Its
dendrites stay inside layer 4 (no apical trunk) and sample the thalamic
relay axons; it excites layer 2/3 and other layer 4 cells. The bulk of a
sensory column's first response is this cell.

Signature (Feldmeyer et al. 1999):
- regular spiking with adaptation; no bursts, little sag
- rest near -70 mV; fires readily to thalamic volleys

Model: Mainen Na/K soma with M-current and SK adaptation; four radial
dendrites with a little Ca.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, spike_width, in_range, fmt


class Cell(base.Cell):
    """Regular, adapting cell with radial dendrites."""
    name = "l4_stellate"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=14, diam=14)
        self.ais = self.sec("ais", L=30, diam=1.0, parent=soma, loc=0.0, nseg=1)
        self.dends = [self.sec(f"dend{i}", L=150, diam=1.2, parent=soma, loc=1.0) for i in range(4)]
        for s in (soma, self.ais):
            self.insert(s, "na", gnabar=1.0 if s is self.ais else 0.25)
            self.insert(s, "kdr", gkbar=0.3 if s is self.ais else 0.12)
            self.insert(s, "km", gkbar=0.002, vhalf=-35, taumax=300)
            self.passive(s, g=0.0001, e=-70)
            s.ena, s.ek = 50, -85
        self.insert(soma, "cal", gcabar=0.0003, vhalf=-10)
        self.insert(soma, "cad", taur=50)
        self.insert(soma, "kca", gkbar=0.001, kd=0.001, tau=30)
        for d in self.dends:
            self.passive(d, g=0.0001, e=-70)
            self.insert(d, "cal", gcabar=0.0001, vhalf=-10)
            self.insert(d, "cad", taur=50)
            self.insert(d, "kca", gkbar=0.0003, kd=0.001, tau=30)
            d.ek = -85

    def exc_targets(self):           # thalamic input along the dendrites
        return [d(x) for d in self.dends for x in (0.3, 0.7)]

    def inh_targets(self):
        return [self.soma(0.5)] + [d(0.2) for d in self.dends]


def t_regular(cell):
    r = clamp(cell, [(400, 800, 0.2)], tstop=1300)
    rest = np.median(r["v"][(r["t"] > 200) & (r["t"] < 400)])
    s = r["spikes"][(r["spikes"] > 400) & (r["spikes"] < 1200)]
    if len(s) < 4:
        return Result(False, f"rest {fmt(rest, ' mV')}; only {len(s)} spikes at 0.2 nA", [("+0.2 nA", r["t"], r["v"])])
    isi = np.diff(s)
    adapt = isi[-2:].mean() / isi[0]
    f = rate(r["spikes"], 500, 1200)
    w = spike_width(r["t"], r["v"], s[1])
    ok = in_range(rest, -80, -60) and in_range(f, 5, 80) and adapt >= 1.2
    return Result(ok, f"rest {fmt(rest, ' mV')}; 0.2 nA -> {fmt(f, ' Hz')}, adaptation {fmt(adapt)}, width {fmt(w, ' ms')}",
                  [("+0.2 nA", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.1, 0.2, 0.4):
        c = type(cell)()
        r = clamp(c, [(400, 800, amp)], tstop=1300)
        rates.append(rate(r["spikes"], 500, 1200))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[2] > rates[1] > rates[0] > 0 and rates[2] < 200
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.1, 0.2, 0.4), rates)), traces)


TESTS = [
    Test("regular adapting firing", t_regular, "rest -80..-60 mV; 5-80 Hz at 0.2 nA; adaptation >= 1.2"),
    Test("rate follows drive", t_drive, "monotonic 0.1/0.2/0.4 nA, < 200 Hz"),
]
