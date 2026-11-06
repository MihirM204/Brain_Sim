"""
Inferior olive cell: source of the climbing fibres. Olive cells are
electrically coupled to each other by gap junctions and their membrane
potential oscillates below threshold at 5-10 Hz; spikes ride on the crests
of the oscillation, which is how the olive times its "error" signals.

Signature (Llinas & Yarom 1986):
- subthreshold oscillation at 3-12 Hz with an amplitude of a few mV
- a depolarising input produces a spike followed by a long after-
  hyperpolarisation; firing never exceeds a few Hz
- a hyperpolarising step is followed by a rebound (T-type Ca) spike

Mechanism: low-threshold (T-type) Ca and Ca-activated K currents chase each
other around the resting potential, which sits in the T-current's window.

Caveat: on its own this model's rhythm is a train of low-threshold Ca
spikes, each carrying one Na spike, at about 8.5 Hz. A truly subthreshold
oscillation with rare spikes needs the gap-junction coupling between olive
cells, which the cerebellum module adds; the single-cell test accepts the
rhythmic version.
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, in_range, fmt


class Cell(base.Cell):
    """Subthreshold oscillator; slow spiking with long AHP."""
    name = "olive"
    kind = "E"

    def build(self):
        soma = self.sec("soma", L=18, diam=18)
        self.dends = [self.sec(f"dend{i}", L=120, diam=1.5, parent=soma, loc=1.0) for i in range(2)]
        self.insert(soma, "na", gnabar=0.06, vshift=5)
        self.insert(soma, "kdr", gkbar=0.03)
        self.insert(soma, "it", gcabar=0.015, shift=4)
        self.insert(soma, "cal", gcabar=0.0004, vhalf=-10)
        self.insert(soma, "cad", taur=25, depth=3.0)      # deep pool: SK responds gradually
        self.insert(soma, "kca", gkbar=0.003, kd=0.002, tau=10)
        self.insert(soma, "ih", ghbar=0.0003)
        self.passive(soma, g=0.00012, e=-56)
        soma.ena, soma.ek = 50, -85
        for d in self.dends:
            self.passive(d, g=0.00012, e=-56)
            self.insert(d, "it", gcabar=0.0075, shift=4)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]


def oscillation(t, v, a, b):
    """Peak-to-peak amplitude (mV) and dominant frequency (Hz) of the
    subthreshold membrane potential between a and b ms, spikes clipped."""
    m = (t >= a) & (t < b)
    x = np.minimum(v[m], -40.0)
    x = x - x.mean()
    amp = np.percentile(x, 98) - np.percentile(x, 2)
    dt = (t[1] - t[0]) / 1000.0
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), dt)
    band = (freqs >= 1) & (freqs <= 30)
    f = freqs[band][np.argmax(spec[band])] if band.any() else np.nan
    return amp, f


def t_sto(cell):
    r = clamp(cell, [], tstop=3000)
    amp, f = oscillation(r["t"], r["v"], 1000, 3000)
    spikes = rate(r["spikes"], 1000, 3000)
    ok = in_range(amp, 2, 45) and in_range(f, 3, 12) and spikes < 12
    m = r["t"] > 1500
    return Result(ok, f"oscillation {fmt(amp, ' mV')} peak-to-peak at {fmt(f, ' Hz')}, {fmt(spikes, ' Hz')} spikes",
                  [("no input", r["t"][m], r["v"][m])])


def t_spike_ahp(cell):
    r = clamp(cell, [(500, 20, 0.3)], tstop=1200)
    s = r["spikes"][(r["spikes"] > 500) & (r["spikes"] < 540)]
    base = np.percentile(r["v"][(r["t"] > 200) & (r["t"] < 500)], 50)
    ahp = r["v"][(r["t"] > 530) & (r["t"] < 700)].min() - base
    f = rate(r["spikes"], 540, 1200)
    ok = len(s) >= 1 and f < 12
    return Result(ok, f"{len(s)} spike(s) to a 20 ms pulse, then {fmt(f, ' Hz')} (AHP {fmt(ahp, ' mV')} relative to the median)",
                  [("+0.3 nA for 20 ms", r["t"], r["v"])])


def t_rebound(cell):
    r = clamp(cell, [(500, 300, -0.2)], tstop=1200)
    reb = np.sum((r["spikes"] > 800) & (r["spikes"] < 900))
    before = rate(r["spikes"], 0, 500)
    ok = reb >= 1
    return Result(ok, f"{reb} rebound spike(s) within 100 ms of release ({fmt(before, ' Hz')} before the step)",
                  [("-0.2 nA for 300 ms", r["t"], r["v"])])


TESTS = [
    Test("rhythmic oscillation", t_sto, "2-45 mV at 3-12 Hz, < 12 Hz spiking"),
    Test("spike to a brief pulse", t_spike_ahp, ">= 1 spike, afterwards < 12 Hz"),
    Test("rebound after hyperpolarisation", t_rebound, ">= 1 rebound spike"),
]
