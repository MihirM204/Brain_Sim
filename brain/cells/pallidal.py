"""
Pallidal cell (globus pallidus, external and internal segments). GABAergic
projection neurons that fire continuously on their own; the basal ganglia
work by pausing them. GPe projects to the subthalamic nucleus (indirect
pathway); GPi is the output nucleus and inhibits the motor thalamus.
Set `subtype` to "GPe" (slower) or "GPi" (faster, as in vivo).

Signature (Nambu & Llinas 1994; Cooper & Stanford 2000):
- tonic regular firing with no input: GPe about 20-40 Hz, GPi 50-80 Hz
- a strong inhibitory input silences the cell; on release it resumes with
  a modest rebound (h-current and T-type Ca)
- rate follows excitatory drive up to 150-200 Hz

Model: the deep-cerebellar-nuclear recipe at a higher pacemaker setting -
persistent Na drive, M and SK brakes, dendritic T current, h-current.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, isi_cv, in_range, fmt


class Cell(base.Cell):
    """Autonomous regular pacemaker; silenced by inhibition."""
    name = "pallidal"
    kind = "I"
    subtype = "GPe"

    def __init__(self, subtype="GPe"):
        self.subtype = subtype
        super().__init__()

    def build(self):
        fast = self.subtype == "GPi"
        soma = self.sec("soma", L=20, diam=20)
        self.dends = [self.sec(f"dend{i}", L=250, diam=1.5, parent=soma, loc=1.0) for i in range(3)]
        self.insert(soma, "na", gnabar=0.4)
        self.insert(soma, "kdr", gkbar=0.16)
        self.insert(soma, "nap", gnabar=0.0015 if fast else 0.0008, vhalf=-50)
        self.insert(soma, "km", gkbar=0.003, vhalf=-35, taumax=300)
        self.insert(soma, "cal", gcabar=0.0002, vhalf=0)
        self.insert(soma, "cad", taur=30)
        self.insert(soma, "kca", gkbar=0.0005 if fast else 0.001, kd=0.0005, tau=15)
        self.insert(soma, "ih", ghbar=0.0004)
        self.passive(soma, g=0.0002, e=-65)
        soma.ena, soma.ek = 50, -85
        for d in self.dends:
            self.passive(d, g=0.0002, e=-65)
            self.insert(d, "it", gcabar=0.01)
            self.insert(d, "ih", ghbar=0.0005)

    def exc_targets(self):           # subthalamic input on the dendrites
        return [d(0.5) for d in self.dends]

    def inh_targets(self):           # striatal input on soma and proximal dendrites
        return [self.soma(0.5)] + [d(0.2) for d in self.dends]


def t_spontaneous(cell):
    r = clamp(cell, [], tstop=2500)
    f = rate(r["spikes"], 500, 2500)
    cv = isi_cv(r["spikes"], 500, 2500)
    lo, hi = (40, 90) if cell.subtype == "GPi" else (15, 50)
    ok = in_range(f, lo, hi) and in_range(cv, 0, 0.3)
    return Result(ok, f"spontaneous {fmt(f, ' Hz')}, ISI CV {fmt(cv)} ({cell.subtype})", [("no input", r["t"], r["v"])])


def t_pause(cell):
    r = clamp(cell, [(500, 300, -0.5)], tstop=1300)
    base = rate(r["spikes"], 0, 500)
    during = rate(r["spikes"], 550, 800)
    after = rate(r["spikes"], 800, 1100)
    ok = during < 2 and after > 0.7 * base
    return Result(ok, f"{fmt(base, ' Hz')} before, {fmt(during, ' Hz')} during -0.5 nA, {fmt(after, ' Hz')} in the 300 ms after release",
                  [("-0.5 nA for 300 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.1, 0.3, 0.6):
        c = type(cell)(cell.subtype)
        r = clamp(c, [(500, 1000, amp)], tstop=1700)
        rates.append(rate(r["spikes"], 600, 1500))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[2] > rates[1] > rates[0] and rates[2] < 250
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.1, 0.3, 0.6), rates)), traces)


TESTS = [
    Test("spontaneous regular firing", t_spontaneous, "GPe 15-50 Hz, GPi 40-90 Hz; ISI CV < 0.3"),
    Test("pause under inhibition", t_pause, "silent during -0.5 nA; resumes at > 0.7x baseline"),
    Test("rate follows drive", t_drive, "monotonic, < 250 Hz"),
]
