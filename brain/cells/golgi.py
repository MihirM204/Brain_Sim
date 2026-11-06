"""
Cerebellar Golgi cell: the inhibitory interneuron of the granular layer.
Receives mossy and parallel fibres, inhibits granule cells.

Signature (Forti et al. 2006):
- fires on its own at about 2-10 Hz, regularly (persistent Na + h-current)
- rate rises with input, up to tens of Hz, with mild adaptation
- hyperpolarising step gives a sag (h-current) and a rebound
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, isi_cv, min_v, mean_v, in_range, fmt


class Cell(base.Cell):
    """Slow regular pacemaker with sag and rebound."""
    name = "golgi"
    kind = "I"

    def build(self):
        soma = self.sec("soma", L=18, diam=18)
        self.dends = [self.sec(f"dend{i}", L=150, diam=1.5, parent=soma, loc=1.0) for i in range(3)]
        self.insert(soma, "na", gnabar=0.15)
        self.insert(soma, "kdr", gkbar=0.06)
        self.insert(soma, "nap", gnabar=0.0005, vhalf=-50)
        self.insert(soma, "km", gkbar=0.002, vhalf=-35, taumax=300)
        self.insert(soma, "cal", gcabar=0.0002, vhalf=0)
        self.insert(soma, "cad", taur=30)
        self.insert(soma, "kca", gkbar=0.002, kd=0.0005, tau=20)
        self.insert(soma, "ih", ghbar=0.0003)
        self.passive(soma, g=0.00015, e=-65)
        soma.ena, soma.ek = 50, -85
        for d in self.dends:
            self.passive(d, g=0.00015, e=-65)
            self.insert(d, "ih", ghbar=0.0001)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]


def t_spontaneous(cell):
    r = clamp(cell, [], tstop=3000)
    f = rate(r["spikes"], 1000, 3000)
    cv = isi_cv(r["spikes"], 1000, 3000)
    ok = in_range(f, 2, 10) and in_range(cv, 0, 0.3)
    return Result(ok, f"spontaneous {fmt(f, ' Hz')}, ISI CV {fmt(cv)}", [("no input", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.05, 0.1, 0.2):
        c = type(cell)()
        r = clamp(c, [(500, 1000, amp)], tstop=1700)
        rates.append(rate(r["spikes"], 600, 1500))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[0] > 10 and rates[2] > rates[0] and in_range(rates[2], 20, 120)
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.05, 0.1, 0.2), rates)), traces)


def t_sag_rebound(cell):
    r = clamp(cell, [(500, 600, -0.15)], tstop=1500)
    t, v = r["t"], r["v"]
    sag = mean_v(t, v, 1000, 1095) - min_v(t, v, 510, 600)
    base_rate = rate(r["spikes"], 0, 500)
    reb_rate = rate(r["spikes"], 1100, 1300)
    ok = sag > 2 and reb_rate > base_rate
    return Result(ok, f"sag {fmt(sag, ' mV')}; rate {fmt(base_rate, ' Hz')} before, {fmt(reb_rate, ' Hz')} in the 200 ms after release",
                  [("-0.15 nA step", t, v)])


TESTS = [
    Test("spontaneous pacemaking", t_spontaneous, "2-10 Hz, ISI CV < 0.3"),
    Test("rate follows drive", t_drive, "> 10 Hz at 0.05 nA, 20-120 Hz at 0.2 nA"),
    Test("sag and rebound", t_sag_rebound, "sag > 2 mV, rebound rate above baseline"),
]
