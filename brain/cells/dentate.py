"""
Dentate granule cell: the hippocampus's input stage and its sparsest
population. Receives the entorhinal perforant path; sends mossy fibres
to CA3. Granule cells fire rarely, which is what makes them a "pattern
separator": few of them are active for any one input, so similar inputs
get different CA3 representations.

Signature (Staley et al. 1992; Lubke et al. 1998):
- very hyperpolarised rest (-80 to -85 mV, inward rectifier)
- high rheobase; fires slowly (a few to ~20 Hz) with strong adaptation
  from Ca-activated K
- never bursts

Model: small soma with two thin dendrites; Mainen Na/K, Kir, M-current,
high-threshold Ca + Ca pool + strong SK.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, spike_width, in_range, fmt


class Cell(base.Cell):
    """Hyperpolarised, sparse-firing, strongly adapting granule cell."""
    name = "dentate"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=10, diam=10)
        self.dends = [self.sec(f"dend{i}", L=200, diam=1.2, parent=soma, loc=1.0) for i in range(2)]
        self.insert(soma, "na", gnabar=0.3)
        self.insert(soma, "kdr", gkbar=0.15)
        self.insert(soma, "km", gkbar=0.003, vhalf=-35, taumax=300)
        self.insert(soma, "cal", gcabar=0.0005, vhalf=-10)
        self.insert(soma, "cad", taur=50)
        self.insert(soma, "kca", gkbar=0.004, kd=0.001, tau=30)
        self.insert(soma, "kir", gkbar=0.0003)
        self.passive(soma, g=0.0001, e=-75)
        soma.ena, soma.ek = 50, -90
        for d in self.dends:
            self.passive(d, g=0.0001, e=-75)
            self.insert(d, "kir", gkbar=0.0003)
            d.ek = -90

    def exc_targets(self):           # perforant path on the outer dendrites
        return [d(x) for d in self.dends for x in (0.5, 0.8)]

    def inh_targets(self):
        return [self.soma(0.5)] + [d(0.2) for d in self.dends]


def t_rest_adapting(cell):
    r = clamp(cell, [(400, 800, 0.2)], tstop=1300)
    rest = np.median(r["v"][(r["t"] > 200) & (r["t"] < 400)])
    s = r["spikes"][(r["spikes"] > 400) & (r["spikes"] < 1200)]
    if len(s) < 4:
        return Result(False, f"rest {fmt(rest, ' mV')}; only {len(s)} spikes at 0.2 nA", [("+0.2 nA", r["t"], r["v"])])
    isi = np.diff(s)
    adapt = isi[-2:].mean() / isi[0]
    f = rate(r["spikes"], 500, 1200)
    w = spike_width(r["t"], r["v"], s[1])
    ok = rest < -75 and in_range(f, 3, 40) and adapt >= 1.5
    return Result(ok, f"rest {fmt(rest, ' mV')}; 0.2 nA -> {fmt(f, ' Hz')}, adaptation {fmt(adapt)}, width {fmt(w, ' ms')}",
                  [("+0.2 nA", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.1, 0.2, 0.3):
        c = type(cell)()
        r = clamp(c, [(400, 800, amp)], tstop=1300)
        rates.append(rate(r["spikes"], 500, 1200))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[2] > rates[1] > rates[0] > 0 and rates[2] < 100
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.1, 0.2, 0.3), rates)), traces)


TESTS = [
    Test("hyperpolarised rest, adapting low-rate firing", t_rest_adapting, "rest < -75 mV; 3-40 Hz at 0.2 nA; adaptation >= 1.5"),
    Test("rate follows drive", t_drive, "monotonic 0.1/0.2/0.3 nA, < 100 Hz"),
]
