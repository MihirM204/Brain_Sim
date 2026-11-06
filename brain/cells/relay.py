"""
Thalamic relay (thalamocortical) cell. Relays sensory and motor signals to
cortex, and receives cortical feedback and reticular inhibition.

Signature (Jahnsen & Llinas 1984; Destexhe et al. 1998):
- tonic mode: from a depolarised level (about -60 mV) a current step gives
  regular single spikes whose rate follows the current ("awake" relay)
- burst mode: from a hyperpolarised level (about -75 to -80 mV) the same
  step gives a low-threshold Ca spike crowned by a burst of 3-10 Na spikes
  a few ms apart
- release from hyperpolarisation gives a rebound burst (the engine of
  sleep spindles and slow waves)

Mechanism: the T-type Ca current is inactivated when depolarised and
de-inactivated when hyperpolarised; the h-current gives the sag.

Model: Destexhe's recipe - Traub-type Na/K (hh2) with a raised threshold,
a modest T current in soma and dendrites, a very high input resistance
(~500 MOhm) so that tens of pA move the cell between modes. The Mainen
Na/K channels used elsewhere do not suit this cell: their deep spike AHP
re-primes the T current and turns the cell into a pacemaker.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Tonic single spikes when depolarised, bursts when hyperpolarised."""
    name = "relay"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=22, diam=22)
        self.dends = [self.sec(f"dend{i}", L=180, diam=2.0, parent=soma, loc=1.0) for i in range(3)]
        self.insert(soma, "hh2", gnabar=0.09, gkbar=0.02, vtraub=-40)
        self.insert(soma, "it", gcabar=0.002, shift=2)
        self.insert(soma, "ih", ghbar=0.00005)
        self.passive(soma, g=0.00005, e=-70)      # ~500 MOhm input resistance
        soma.ena, soma.ek = 50, -100
        for d in self.dends:
            self.passive(d, g=0.00005, e=-70)
            self.insert(d, "it", gcabar=0.002, shift=2)
            self.insert(d, "ih", ghbar=0.00005)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]

    def inh_targets(self):
        return [self.soma(0.5), self.dends[0](0.2)]


def _first_burst(spikes, t0, win=40):
    s = spikes[(spikes >= t0) & (spikes < t0 + win)]
    if len(s) < 2:
        return len(s), np.nan
    return len(s), np.diff(s).mean()


def t_tonic(cell):
    # a small standing current holds the cell near -60; the step on top gives tonic spikes
    r = clamp(cell, [(0, 1400, 0.01), (400, 800, 0.1)], tstop=1400)
    hold = np.median(r["v"][(r["t"] > 300) & (r["t"] < 400)])
    n, isi = _first_burst(r["spikes"], 400)
    f = rate(r["spikes"], 500, 1200)
    ok = in_range(hold, -66, -52) and f >= 10 and (np.isnan(isi) or isi > 12)
    return Result(ok, f"held at {fmt(hold, ' mV')}; step gives {fmt(f, ' Hz')} tonic, first interval {fmt(isi, ' ms')}",
                  [("+0.01 nA bias, +0.1 nA step", r["t"], r["v"])])


def t_burst(cell):
    r = clamp(cell, [(0, 1400, -0.06), (400, 800, 0.15)], tstop=1400)
    hold = np.median(r["v"][(r["t"] > 300) & (r["t"] < 400)])
    quiet = np.sum(r["spikes"] < 400)
    n, isi = _first_burst(r["spikes"], 400, win=40)
    later = rate(r["spikes"], 500, 1200)
    ok = in_range(hold, -85, -68) and quiet == 0 and n >= 3 and isi < 10
    return Result(ok, f"held at {fmt(hold, ' mV')}; step gives an initial burst of {n} spikes (interval {fmt(isi, ' ms')}), then {fmt(later, ' Hz')}",
                  [("-0.06 nA bias, +0.15 nA step", r["t"], r["v"])])


def t_rebound(cell):
    r = clamp(cell, [(400, 300, -0.1)], tstop=1100)
    n, isi = _first_burst(r["spikes"], 700, win=80)
    sag = np.median(r["v"][(r["t"] > 650) & (r["t"] < 700)]) - r["v"][(r["t"] > 410) & (r["t"] < 500)].min()
    ok = n >= 2 and sag > 1
    return Result(ok, f"rebound of {n} spikes (interval {fmt(isi, ' ms')}), sag {fmt(sag, ' mV')}",
                  [("-0.1 nA for 300 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.1, 0.2):
        c = type(cell)()
        r = clamp(c, [(400, 800, amp)], tstop=1300)
        rates.append(rate(r["spikes"], 500, 1200))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[1] > rates[0] > 10 and rates[1] < 250
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.1, 0.2), rates)), traces)


TESTS = [
    Test("tonic mode when depolarised", t_tonic, "held -66..-52 mV; >= 10 Hz; no onset burst"),
    Test("burst mode when hyperpolarised", t_burst, "held -85..-68 mV, quiet; onset burst >= 3 spikes, interval < 10 ms"),
    Test("rebound burst", t_rebound, ">= 2 spikes on release, sag > 1 mV"),
    Test("rate follows drive", t_drive, "monotonic, < 250 Hz"),
]
