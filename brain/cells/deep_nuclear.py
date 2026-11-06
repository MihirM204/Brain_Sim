"""
Deep cerebellar nuclear cell: the cerebellum's output. Receives constant
inhibition from Purkinje cells and excitation from mossy and climbing fibre
collaterals; projects to the motor thalamus.

Signature (Aizenman & Linden 1999; Llinas & Muhlethaler 1988):
- fires spontaneously at about 10-30 Hz, regularly
- a period of hyperpolarisation (Purkinje inhibition) is followed by a
  rebound burst, from the T-type Ca current and h-current
- rate follows depolarising input
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, isi_cv, in_range, fmt


class Cell(base.Cell):
    """Spontaneously active, rebound-bursting output cell."""
    name = "deep_nuclear"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=22, diam=22)
        self.dends = [self.sec(f"dend{i}", L=200, diam=2.0, parent=soma, loc=1.0) for i in range(3)]
        # soma: pacemaker (persistent Na) with an M-current so that strong
        # depolarisation cannot lock it into a plateau
        self.insert(soma, "na", gnabar=0.25)
        self.insert(soma, "kdr", gkbar=0.1)
        self.insert(soma, "nap", gnabar=0.0005, vhalf=-50)
        self.insert(soma, "km", gkbar=0.003, vhalf=-35, taumax=300)
        self.insert(soma, "cal", gcabar=0.0002, vhalf=0)
        self.insert(soma, "cad", taur=30)
        self.insert(soma, "kca", gkbar=0.002, kd=0.0005, tau=15)
        self.insert(soma, "ih", ghbar=0.0004)
        self.passive(soma, g=0.0002, e=-65)      # ~100 MOhm input resistance
        soma.ena, soma.ek = 50, -85
        # dendrites carry the T-type Ca current that makes the rebound burst
        for d in self.dends:
            self.passive(d, g=0.0002, e=-65)
            self.insert(d, "it", gcabar=0.015)
            self.insert(d, "ih", ghbar=0.0005)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]

    def inh_targets(self):
        return [self.soma(0.5)] + [d(0.2) for d in self.dends]


def t_spontaneous(cell):
    r = clamp(cell, [], tstop=2500)
    f = rate(r["spikes"], 500, 2500)
    cv = isi_cv(r["spikes"], 500, 2500)
    ok = in_range(f, 10, 30) and in_range(cv, 0, 0.3)
    return Result(ok, f"spontaneous {fmt(f, ' Hz')}, ISI CV {fmt(cv)}", [("no input", r["t"], r["v"])])


def t_rebound(cell):
    r = clamp(cell, [(500, 300, -0.8)], tstop=1300)
    base = rate(r["spikes"], 0, 500)
    during = rate(r["spikes"], 550, 800)
    after = r["spikes"][(r["spikes"] > 800) & (r["spikes"] < 950)]
    peak = len(after) / 0.15                      # mean rate over the 150 ms after release
    ok = during < 2 and len(after) >= 4 and peak > 1.4 * max(base, 1)
    return Result(ok, f"{fmt(base, ' Hz')} before, {fmt(during, ' Hz')} during inhibition, rebound {fmt(peak, ' Hz')} over the next 150 ms ({len(after)} spikes)",
                  [("-0.8 nA for 300 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.1, 0.3):
        c = type(cell)()
        r = clamp(c, [(500, 1000, amp)], tstop=1700)
        rates.append(rate(r["spikes"], 600, 1500))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[1] > rates[0] > 10 and rates[1] < 200
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.1, 0.3), rates)), traces)


TESTS = [
    Test("spontaneous firing", t_spontaneous, "10-30 Hz, ISI CV < 0.3"),
    Test("rebound burst after inhibition", t_rebound, "silent during -0.8 nA; >= 4 spikes at > 1.4x baseline rate on release"),
    Test("rate follows drive", t_drive, "monotonic, < 200 Hz"),
]
