"""
Cerebellar granule cell: the smallest and most numerous neuron in the brain.
Four short dendrites each receive one mossy fibre. Tiny size means a huge
input resistance, so a few coincident inputs drive it to threshold, but a
fast A-type K current keeps single inputs from doing so.

Signature:
- silent at rest
- one mossy-fibre input alone does not fire it; three together do
- fires at high rates (up to 100+ Hz) during strong input, with little adaptation
"""
import numpy as np
from neuron import h

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Tiny coincidence detector."""
    name = "granule"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=6, diam=6, nseg=1)
        self.dends = [self.sec(f"dend{i}", L=15, diam=0.7, parent=soma, loc=1.0, nseg=1) for i in range(4)]
        self.insert(soma, "na", gnabar=0.2)
        self.insert(soma, "kdr", gkbar=0.12)
        self.insert(soma, "ka", gkbar=0.01, vhalf_m=-45, vhalf_h=-75, tau_h=20)
        self.passive(soma, g=0.0004, e=-72)
        soma.ena, soma.ek = 50, -88
        for d in self.dends:
            self.passive(d, g=0.0004, e=-72)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]       # one mossy fibre per dendrite


def _mossy(cell, dend_ids, t0, weight=0.0004):
    """One synaptic event on each listed dendrite at time t0."""
    for i in dend_ids:
        syn = h.Exp2Syn(cell.dends[i](0.5)); syn.tau1, syn.tau2, syn.e = 0.3, 2.0, 0
        st = h.NetStim(); st.start, st.number, st.noise = t0, 1, 0
        nc = h.NetCon(st, syn); nc.weight[0] = weight; nc.delay = 0
        cell.attach(syn, st, nc)


def t_silent(cell):
    r = clamp(cell, [], tstop=600)
    f = rate(r["spikes"], 100, 600)
    return Result(f == 0, f"spontaneous {fmt(f, ' Hz')}", [("no input", r["t"], r["v"])])


def t_coincidence(cell):
    traces, counts = [], []
    for n in (1, 2, 3, 4):
        c = type(cell)()
        _mossy(c, list(range(n)), 100)
        r = clamp(c, [], tstop=160)
        counts.append(int(np.sum((r["spikes"] > 100) & (r["spikes"] < 130))))
        traces.append((f"{n} mossy fibre{'s' if n > 1 else ''}", r["t"], r["v"]))
    ok = counts[0] == 0 and counts[2] >= 1 and counts[3] >= 1
    return Result(ok, "spikes for 1/2/3/4 coincident inputs: " + "/".join(map(str, counts)), traces)


def t_fast(cell):
    r = clamp(cell, [(100, 300, 0.03)], tstop=450)
    f = rate(r["spikes"], 120, 400)
    s = r["spikes"][(r["spikes"] > 120) & (r["spikes"] < 400)]
    adapt = (np.diff(s)[-1] / np.diff(s)[0]) if len(s) > 3 else np.nan
    ok = in_range(f, 40, 250) and in_range(adapt, 0.5, 2.0)
    return Result(ok, f"0.03 nA: {fmt(f, ' Hz')}, last/first interval {fmt(adapt)}",
                  [("+0.03 nA", r["t"], r["v"])])


TESTS = [
    Test("silent at rest", t_silent, "0 Hz"),
    Test("coincidence detection", t_coincidence, "0 spikes for 1 input; >= 1 for 3 and 4"),
    Test("fast, non-adapting", t_fast, "40-250 Hz at 0.03 nA; interval ratio 0.5-2"),
]
