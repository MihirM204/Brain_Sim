"""
Striatal medium spiny neuron (MSN): 95% of striatal cells, the input stage
of the basal ganglia. D1-type cells start the direct ("go") pathway and
D2-type cells the indirect ("no-go") pathway; the two are the same cell
electrically and differ in their dopamine receptors, which the striatum
module handles. Set `subtype` to "D1" or "D2".

Signature (Nisenbaum & Wilson 1995; Mahon et al. 2000):
- very hyperpolarised rest (about -85 mV) from an inward-rectifier K
  current, so the cell is silent without strong convergent input
- inward rectification: the same current hyperpolarises less than it
  depolarises, because the rectifier closes as the cell depolarises
- a long ramp to the first spike (tens to hundreds of ms) from a slowly
  inactivating A-type K current
- a shallow, graded rate thereafter (a few Hz near threshold, tens of Hz
  with strong drive), from Ca-activated K adaptation

Model: Traub-type Na/K; Kir in soma and dendrites; slowly inactivating
A current (inactivation half-point near -55 mV so a window persists at
threshold); small M current; high-threshold Ca + Ca pool + SK.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Hyperpolarised, rectifying, delayed-firing projection neuron."""
    name = "msn"
    kind = "I"
    subtype = "D1"

    def __init__(self, subtype="D1"):
        self.subtype = subtype
        super().__init__()

    def build(self):
        soma = self.sec("soma", L=15, diam=15)
        self.dends = [self.sec(f"dend{i}", L=150, diam=1.2, parent=soma, loc=1.0) for i in range(4)]
        self.insert(soma, "hh2", gnabar=0.1, gkbar=0.01, vtraub=-55)
        self.insert(soma, "ka", gkbar=0.006, vhalf_m=-27, vhalf_h=-55, tau_h=200)
        self.insert(soma, "km", gkbar=0.001, vhalf=-35, taumax=300)
        self.insert(soma, "kir", gkbar=0.0003)
        self.insert(soma, "cal", gcabar=0.0003, vhalf=-10)
        self.insert(soma, "cad", taur=50, depth=1.0)
        self.insert(soma, "kca", gkbar=0.002, kd=0.001, tau=20)
        self.passive(soma, g=0.00015, e=-75)
        soma.ena, soma.ek = 50, -90
        for d in self.dends:
            self.passive(d, g=0.00015, e=-75)
            self.insert(d, "kir", gkbar=0.0003)
            self.insert(d, "ka", gkbar=0.003, vhalf_m=-27, vhalf_h=-55, tau_h=200)
            d.ek = -90

    def exc_targets(self):           # cortical and thalamic input on the spiny dendrites
        return [d(x) for d in self.dends for x in (0.4, 0.8)]

    def inh_targets(self):
        return [self.soma(0.5)] + [d(0.2) for d in self.dends]


def t_rest_rectification(cell):
    r0 = clamp(cell, [], tstop=600)
    rest = np.median(r0["v"][r0["t"] > 400])
    rp = clamp(type(cell)(), [(400, 300, 0.1)], tstop=800)
    rn = clamp(type(cell)(), [(400, 300, -0.1)], tstop=800)
    dp = np.median(rp["v"][(rp["t"] > 600) & (rp["t"] < 700)]) - rest
    dn = np.median(rn["v"][(rn["t"] > 600) & (rn["t"] < 700)]) - rest
    ratio = abs(dn) / max(dp, 1e-6)
    ok = rest < -78 and ratio < 0.85 and len(rp["spikes"]) == 0
    return Result(ok, f"rest {fmt(rest, ' mV')}; +0.1 nA -> {dp:+.1f} mV, -0.1 nA -> {dn:+.1f} mV (ratio {fmt(ratio)})",
                  [("+0.1 nA", rp["t"], rp["v"]), ("-0.1 nA", rn["t"], rn["v"])])


def t_delayed_firing(cell):
    r = clamp(cell, [(400, 1000, 0.4)], tstop=1500)
    s = r["spikes"][r["spikes"] > 400] - 400
    latency = s[0] if len(s) else np.nan
    f = rate(r["spikes"], 900, 1400)
    ok = len(s) > 0 and latency > 50 and in_range(f, 3, 50)
    return Result(ok, f"0.4 nA: first spike after {fmt(latency, ' ms')}, then {fmt(f, ' Hz')}",
                  [("+0.4 nA for 600 ms", r["t"], r["v"])])


def t_drive(cell):
    rates, traces = [], []
    for amp in (0.5, 0.8):
        c = type(cell)()
        r = clamp(c, [(400, 1000, amp)], tstop=1500)
        rates.append(rate(r["spikes"], 900, 1400))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = rates[1] > rates[0] > 5 and rates[1] < 150
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip((0.5, 0.8), rates)), traces)


TESTS = [
    Test("hyperpolarised rest, inward rectification", t_rest_rectification, "rest < -78 mV; hyperpolarising deflection < 0.85x depolarising"),
    Test("delayed first spike, low rate", t_delayed_firing, "latency > 50 ms at 0.4 nA; then 3-50 Hz"),
    Test("rate follows drive", t_drive, "monotonic, < 150 Hz"),
]
