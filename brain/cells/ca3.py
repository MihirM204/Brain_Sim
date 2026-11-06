"""
CA3 pyramidal cell: the hippocampus's autoassociative stage. Receives the
dentate mossy fibres (proximal apical) and the recurrent collaterals of
other CA3 cells; projects to CA1 by the Schaffer collaterals.

Signature (Wong & Prince 1981; Traub et al. 1991):
- intrinsically bursting: a brief input triggers a dendritic Ca spike that
  carries a burst of 3-5 somatic spikes, followed by a long, deep
  afterhyperpolarisation
- a sustained current gives an onset burst and then slow, adapting
  single spikes (a few to tens of Hz)
- bursts are the unit of CA3 output: one burst drives the recurrent
  network and the Schaffer synapses far more than single spikes

Model: the pyramidal plan with a low-threshold, high-density dendritic Ca
current and a dendritic SK current tuned to end the Ca spike (the
Pinsky-Rinzel soma-dendrite "ping-pong").
"""
import numpy as np

from brain.cells import pyramidal as P
from brain.testing import Test, Result, clamp, rate, fmt


class Cell(P.Pyramidal):
    """Intrinsically bursting pyramidal cell."""
    name = "ca3"
    g_cal = 0.0005
    g_cal_dend = 0.001
    cal_vhalf = -25.0
    g_kca = 0.001
    g_km = 0.002
    dend_kca, dend_kca_tau = 0.0006, 30.0

    def build(self):
        super().build()
        for d in self.dendrites:
            for seg in d:
                seg.kca.gkbar = self.dend_kca
                seg.kca.tau = self.dend_kca_tau


def t_burst(cell):
    r = clamp(cell, [(500, 5, 1.0)], tstop=900)
    rest = np.median(r["v"][(r["t"] > 200) & (r["t"] < 500)])
    s = r["spikes"][(r["spikes"] > 500) & (r["spikes"] < 540)]
    ahp = r["v"][(r["t"] > 560) & (r["t"] < 800)].min() - rest
    ok = len(s) >= 3 and ahp < -5
    return Result(ok, f"5 ms pulse -> burst of {len(s)} spikes (" + ", ".join(f"{x - 500:.0f}" for x in s) + f" ms), then AHP {fmt(ahp, ' mV')}",
                  [("+1 nA for 5 ms", r["t"], r["v"])])


def t_burst_then_slow(cell):
    r = clamp(cell, [(400, 800, 0.6)], tstop=1300)
    s = r["spikes"][(r["spikes"] > 400) & (r["spikes"] < 1200)]
    isi = np.diff(s)
    f = rate(r["spikes"], 600, 1200)
    ok = len(isi) >= 2 and isi[0] < 15 and 2 <= f <= 40
    return Result(ok, f"0.6 nA: onset burst (first interval {fmt(isi[0] if len(isi) else np.nan, ' ms')}), then {fmt(f, ' Hz')}",
                  [("+0.6 nA", r["t"], r["v"])])


TESTS = [
    Test("burst to a brief pulse", t_burst, ">= 3 spikes in 40 ms; AHP deeper than -5 mV"),
    Test("onset burst, then slow firing", t_burst_then_slow, "first interval < 15 ms; steady 2-40 Hz at 0.6 nA"),
    Test("h-current sag", P.t_sag, "sag > 1 mV at -0.3 nA"),
]
