"""
Subthalamic nucleus (STN) cell: the only glutamatergic nucleus of the
basal ganglia. Driven by cortex (hyperdirect pathway) and inhibited by GPe
(indirect pathway); excites GPi, GPe and substantia nigra. Its
pathological synchrony with GPe at 15-30 Hz is the beta rhythm of
Parkinson's disease, and the target of deep brain stimulation.

Signature (Bevan & Wilson 1999; Beurrier et al. 1999):
- spontaneous regular firing at 10-30 Hz (persistent Na pacemaking)
- a hyperpolarising input (GPe inhibition) silences it; release gives a
  dense rebound burst (T-type Ca, h-current)
- rate follows cortical drive up to 200+ Hz

Model: the thalamic-relay recipe (Traub-type Na/K, T current in soma and
dendrites, high input resistance) plus a persistent Na current for the
pacemaking and a small M current to set its rate.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, isi_cv, in_range, fmt


class Cell(base.Cell):
    """Spontaneously active glutamatergic cell with rebound bursts."""
    name = "stn"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=18, diam=18)
        self.dends = [self.sec(f"dend{i}", L=200, diam=1.5, parent=soma, loc=1.0) for i in range(2)]
        self.insert(soma, "hh2", gnabar=0.09, gkbar=0.02, vtraub=-40)
        self.insert(soma, "it", gcabar=0.002, shift=2)
        self.insert(soma, "ih", ghbar=0.00005)
        self.insert(soma, "nap", gnabar=0.00018, vhalf=-50)
        self.insert(soma, "km", gkbar=0.0003, vhalf=-35, taumax=300)
        self.passive(soma, g=0.00005, e=-70)      # ~500 MOhm input resistance
        soma.ena, soma.ek = 50, -100
        for d in self.dends:
            self.passive(d, g=0.00005, e=-70)
            self.insert(d, "it", gcabar=0.002, shift=2)
            self.insert(d, "ih", ghbar=0.00005)

    def exc_targets(self):           # cortical (hyperdirect) input
        return [d(0.5) for d in self.dends]

    def inh_targets(self):           # GPe input on soma and proximal dendrites
        return [self.soma(0.5)] + [d(0.2) for d in self.dends]


def t_spontaneous(cell):
    r = clamp(cell, [], tstop=2500)
    f = rate(r["spikes"], 500, 2500)
    cv = isi_cv(r["spikes"], 500, 2500)
    ok = in_range(f, 10, 30) and in_range(cv, 0, 0.3)
    return Result(ok, f"spontaneous {fmt(f, ' Hz')}, ISI CV {fmt(cv)}", [("no input", r["t"], r["v"])])


def t_rebound(cell):
    r = clamp(cell, [(500, 300, -0.1)], tstop=1300)
    base = rate(r["spikes"], 200, 500)
    during = rate(r["spikes"], 550, 800)
    after = r["spikes"][(r["spikes"] > 800) & (r["spikes"] < 900)]
    peak = len(after) / 0.1
    ok = during < 2 and len(after) >= 4 and peak > 1.5 * max(base, 1)
    return Result(ok, f"{fmt(base, ' Hz')} before, {fmt(during, ' Hz')} during inhibition, rebound {fmt(peak, ' Hz')} over the next 100 ms ({len(after)} spikes)",
                  [("-0.1 nA for 300 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.05, 0.1, 0.2):
        c = type(cell)()
        r = clamp(c, [(500, 1000, amp)], tstop=1700)
        rates.append(rate(r["spikes"], 600, 1500))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[2] > rates[1] > rates[0] > 10 and rates[2] < 300
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.05, 0.1, 0.2), rates)), traces)


TESTS = [
    Test("spontaneous firing", t_spontaneous, "10-30 Hz, ISI CV < 0.3"),
    Test("rebound burst after inhibition", t_rebound, "silent during -0.1 nA; >= 4 spikes in 100 ms at > 1.5x baseline on release"),
    Test("rate follows drive", t_drive, "monotonic, < 300 Hz"),
]
