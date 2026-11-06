"""
Thalamic reticular cell: the GABAergic sheet wrapped around the thalamus.
Receives collaterals of thalamocortical and corticothalamic axons and
inhibits relay cells; reticular cells are the pacemaker of sleep spindles.

Signature (Huguenard & Prince 1992; Destexhe et al. 1996):
- tonic mode: fast regular single spikes when depolarised (up to 200+ Hz)
- burst mode: from a hyperpolarised level a step gives a long low-
  threshold Ca spike carrying a burst of 5-15 spikes at 2-4 ms intervals,
  longer than a relay cell's because the reticular T current is slower
- a rebound burst on release from hyperpolarisation, followed by a
  Ca-activated K afterhyperpolarisation

Model: Destexhe's recipe - Traub-type Na/K (hh2), the slow reticular
T current (it2) in soma and dendrites, a Ca pool with a small SK current
for the post-burst AHP.
"""
import numpy as np

from brain.cells import base
from brain.cells.relay import _first_burst
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Fast tonic spikes when depolarised; long bursts when hyperpolarised."""
    name = "reticular"
    kind = "I"

    def build(self):
        soma = self.sec("soma", L=20, diam=20)
        self.dends = [self.sec(f"dend{i}", L=200, diam=1.5, parent=soma, loc=1.0) for i in range(2)]
        self.insert(soma, "hh2", gnabar=0.2, gkbar=0.02, vtraub=-50)
        self.insert(soma, "it2", gcabar=0.002, shift=2)
        self.insert(soma, "cad", taur=5, depth=1.0)
        self.insert(soma, "kca", gkbar=0.0005, kd=0.002, tau=10)
        self.passive(soma, g=0.00015, e=-75)      # ~200 MOhm input resistance
        soma.ena, soma.ek = 50, -100
        for d in self.dends:
            self.passive(d, g=0.00015, e=-75)
            self.insert(d, "it2", gcabar=0.002, shift=2)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]

    def inh_targets(self):
        return [self.soma(0.5)]


def t_tonic(cell):
    r = clamp(cell, [(0, 1400, 0.04), (400, 800, 0.1)], tstop=1400)
    hold = np.median(r["v"][(r["t"] > 300) & (r["t"] < 400)])
    n, isi = _first_burst(r["spikes"], 400)
    f = rate(r["spikes"], 500, 1200)
    ok = in_range(hold, -72, -56) and f >= 10 and (np.isnan(isi) or isi > 8)
    return Result(ok, f"held at {fmt(hold, ' mV')}; step gives {fmt(f, ' Hz')} tonic, first interval {fmt(isi, ' ms')}",
                  [("+0.04 nA bias, +0.1 nA step", r["t"], r["v"])])


def t_burst(cell):
    r = clamp(cell, [(0, 1400, -0.05), (400, 800, 0.15)], tstop=1400)
    hold = np.median(r["v"][(r["t"] > 300) & (r["t"] < 400)])
    quiet = np.sum(r["spikes"] < 400)
    n, isi = _first_burst(r["spikes"], 400, win=60)
    ok = in_range(hold, -92, -74) and quiet == 0 and n >= 4 and isi < 8
    return Result(ok, f"held at {fmt(hold, ' mV')}; step gives a burst of {n} spikes (interval {fmt(isi, ' ms')})",
                  [("-0.05 nA bias, +0.15 nA step", r["t"], r["v"])])


def t_rebound(cell):
    r = clamp(cell, [(400, 300, -0.15)], tstop=1100)
    n, isi = _first_burst(r["spikes"], 700, win=150)
    base = np.median(r["v"][(r["t"] > 200) & (r["t"] < 400)])
    ahp = r["v"][(r["t"] > 760) & (r["t"] < 1000)].min() - base
    ok = n >= 4
    return Result(ok, f"rebound burst of {n} spikes (interval {fmt(isi, ' ms')}), afterwards {fmt(ahp, ' mV')} relative to rest",
                  [("-0.15 nA for 300 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.15, 0.3):
        c = type(cell)()
        r = clamp(c, [(400, 800, amp)], tstop=1300)
        rates.append(rate(r["spikes"], 500, 1200))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[1] > rates[0] > 10 and rates[1] < 400
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.15, 0.3), rates)), traces)


TESTS = [
    Test("tonic mode when depolarised", t_tonic, "held -72..-56 mV; >= 10 Hz; no onset burst"),
    Test("burst mode when hyperpolarised", t_burst, "held -92..-74 mV, quiet; burst >= 4 spikes, interval < 8 ms"),
    Test("rebound burst", t_rebound, ">= 4 spikes within 150 ms of release"),
    Test("rate follows drive", t_drive, "monotonic, < 400 Hz"),
]
