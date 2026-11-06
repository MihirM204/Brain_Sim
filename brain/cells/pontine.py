"""
Pontine nucleus relay cell. Receives a copy of motor cortex output and
passes it on, as mossy fibres, to the cerebellar granule cells.

Signature:
- silent without input
- fires regularly in proportion to input current (no bursting, little adaptation)
- relays a train of strong synaptic inputs one-for-one with short latency
"""
import numpy as np
from neuron import h

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Compact, fast, faithful relay."""
    name = "pontine"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=15, diam=15)
        self.dends = [self.sec(f"dend{i}", L=100, diam=1.5, parent=soma, loc=1.0) for i in range(2)]
        self.insert(soma, "na", gnabar=0.15)
        self.insert(soma, "kdr", gkbar=0.06)
        self.passive(soma, g=0.0003, e=-68)
        soma.ena, soma.ek = 50, -85
        for d in self.dends:
            self.passive(d, g=0.0003, e=-68)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]


def t_silent(cell):
    r = clamp(cell, [], tstop=1000)
    f = rate(r["spikes"], 200, 1000)
    return Result(f == 0, f"spontaneous {fmt(f, ' Hz')}", [("no input", r["t"], r["v"])])


def t_fi(cell):
    rates, traces = [], []
    amps = (0.02, 0.04, 0.08, 0.12)   # a small cell: these are large currents for it
    for amp in amps:
        c = type(cell)()
        r = clamp(c, [(100, 500, amp)], tstop=700)
        rates.append(rate(r["spikes"], 150, 600))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    mono = all(b >= a for a, b in zip(rates, rates[1:]))
    ok = mono and in_range(rates[1], 10, 80) and rates[3] > rates[1]
    return Result(ok, "f-I: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip(amps, rates)), traces)


def t_relay(cell):
    syn = h.Exp2Syn(cell.exc_targets()[0]); syn.tau1, syn.tau2, syn.e = 0.5, 3.0, 0
    stim = h.NetStim(); stim.start, stim.interval, stim.number, stim.noise = 100, 50, 20, 0
    nc = h.NetCon(stim, syn); nc.weight[0] = 0.01; nc.delay = 0
    cell.attach(syn, stim, nc)
    r = clamp(cell, [], tstop=1200)
    inputs = 100 + 50 * np.arange(20)
    hits = 0
    lat = []
    for t0 in inputs:
        s = r["spikes"][(r["spikes"] >= t0) & (r["spikes"] < t0 + 10)]
        if len(s) == 1:
            hits += 1
            lat.append(s[0] - t0)
    ok = hits >= 18 and np.mean(lat) < 5
    return Result(ok, f"{hits}/20 inputs relayed as exactly one spike, latency {fmt(np.mean(lat) if lat else np.nan, ' ms')}",
                  [("20 Hz synaptic train", r["t"], r["v"])])


TESTS = [
    Test("silent at rest", t_silent, "0 Hz"),
    Test("rate follows current", t_fi, "monotonic; 10-80 Hz at 0.04 nA"),
    Test("one-for-one relay", t_relay, ">= 18 of 20 inputs -> one spike each, latency < 5 ms"),
]
