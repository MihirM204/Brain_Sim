"""
Striatal fast-spiking interneuron (parvalbumin). Only 1-2% of striatal
cells, but each one inhibits hundreds of medium spiny neurons through
synapses on their somata, so they set the timing of striatal output.

Signature (Kawaguchi 1993; Koos & Tepper 1999):
- rests near -75 mV, silent
- narrow spikes (< 0.6 ms at half height) with a deep, fast AHP
- fires at high rates (100-300 Hz) with almost no adaptation
- abrupt onset: a sharp threshold, then a high rate at once

Model: Traub-type Na/K at high density (the Traub K current is fast enough
to repolarise in a fraction of a millisecond), a small inward rectifier,
a firm leak so that the rate stays in range at physiological currents.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, spike_width, in_range, fmt


class Cell(base.Cell):
    """Narrow-spiking, non-adapting, high-rate interneuron."""
    name = "striatal_fs"
    kind = "I"

    def build(self):
        soma = self.sec("soma", L=15, diam=15)
        self.dends = [self.sec(f"dend{i}", L=120, diam=1.0, parent=soma, loc=1.0) for i in range(3)]
        self.insert(soma, "hh2", gnabar=0.2, gkbar=0.2, vtraub=-55)
        self.insert(soma, "kir", gkbar=0.0001)
        self.passive(soma, g=0.0005, e=-70)
        soma.ena, soma.ek = 50, -90
        for d in self.dends:
            self.passive(d, g=0.0005, e=-70)
            self.insert(d, "kir", gkbar=0.0001)
            d.ek = -90

    def exc_targets(self):
        return [d(0.5) for d in self.dends]

    def inh_targets(self):
        return [self.soma(0.5)]


def t_spike_shape(cell):
    r = clamp(cell, [(400, 600, 0.3)], tstop=1100)
    s = r["spikes"][r["spikes"] > 400]
    rest = np.median(r["v"][(r["t"] > 200) & (r["t"] < 400)])
    if len(s) < 5:
        return Result(False, f"only {len(s)} spikes at 0.3 nA", [("+0.3 nA", r["t"], r["v"])])
    w = spike_width(r["t"], r["v"], s[2])
    isi = np.diff(s)
    adapt = isi[-3:].mean() / isi[:3].mean()
    f = rate(r["spikes"], 500, 1000)
    ok = rest < -65 and w < 0.6 and in_range(f, 50, 300) and adapt < 1.3
    return Result(ok, f"rest {fmt(rest, ' mV')}; 0.3 nA -> {fmt(f, ' Hz')}, width {fmt(w, ' ms')}, adaptation {fmt(adapt)}",
                  [("+0.3 nA", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.2, 0.3, 0.5):
        c = type(cell)()
        r = clamp(c, [(400, 600, amp)], tstop=1100)
        rates.append(rate(r["spikes"], 500, 1000))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[2] > rates[1] > rates[0] and rates[2] < 450 and rates[0] < 150
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.2, 0.3, 0.5), rates)), traces)


TESTS = [
    Test("narrow, non-adapting spikes", t_spike_shape, "rest < -65 mV; width < 0.6 ms; 50-300 Hz at 0.3 nA; adaptation < 1.3"),
    Test("rate follows drive", t_drive, "monotonic; < 150 Hz at 0.2 nA, < 450 Hz at 0.5 nA"),
]
