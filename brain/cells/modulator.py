"""
Neuromodulator pacemaker cell: dopamine (substantia nigra), noradrenaline
(locus coeruleus), serotonin (raphe) and acetylcholine (basal forebrain)
neurons share this design.

Signature (Grace & Bunney 1984 and later work on all four groups):
- fires on its own at about 1-5 Hz, very regularly, with no input
- broad spikes (about 1-2 ms) followed by a deep, slow after-hyperpolarisation
- cannot fire fast: strong input gives at most ~15 Hz
- a hyperpolarising step shows an h-current "sag" and rebound firing

Mechanism: a persistent Na and L-type Ca current slowly depolarise the cell
between spikes; each spike admits Ca, which opens SK (kca) channels and
produces the long AHP that sets the slow rhythm. The persistent Na current
inactivates slowly and an M-current builds up during long depolarisation, so
under strong drive the cell goes into depolarisation block and comes out of
it again when the drive stops (Grace & Bunney; Tucker et al. 2012).
- recovers from depolarisation block within seconds of a strong input ending
"""
import numpy as np

from brain.cells import base
from brain.testing import Test, Result, clamp, rate, isi_cv, spike_width, ahp_depth, min_v, mean_v, in_range, fmt


class Cell(base.Cell):
    """Slow pacemaker; broad spikes; deep slow AHP."""
    name = "modulator"
    kind = "M"          # neuromodulatory

    def build(self):
        soma = self.sec("soma", L=25, diam=25)
        d1 = self.sec("dend1", L=200, diam=2.0, parent=soma, loc=1.0)
        d2 = self.sec("dend2", L=200, diam=2.0, parent=soma, loc=0.0)
        self.dends = [d1, d2]

        # soma: slow, broad spikes
        # low Na density -> broad spikes; L-type Ca + SK -> long AHP
        self.insert(soma, "na", gnabar=0.05)
        self.insert(soma, "kdr", gkbar=0.009)
        self.passive(soma, g=0.00004, e=-62)
        # persistent Na with slow inactivation: drives the pacemaker, and switches
        # off after seconds of depolarisation so a strong input (or a reward
        # current) cannot leave the cell latched in depolarisation block
        self.insert(soma, "napi", gnabar=0.001, hvhalf=-55, htau=1000)
        self.insert(soma, "km", gkbar=0.001, vhalf=-35)    # M-current: pulls a long-depolarised cell back down
        self.insert(soma, "cal", gcabar=0.0002, vhalf=0)
        self.insert(soma, "cad", taur=40)
        self.insert(soma, "kca", gkbar=0.004, kd=0.0005, tau=40)
        self.insert(soma, "ih", ghbar=0.00015)
        soma.ek = -85
        soma.ena = 50
        # dendrites: passive with a little h-current
        for d in self.dends:
            self.passive(d, g=0.00004, e=-62)
            self.insert(d, "ih", ghbar=0.00008)

    def exc_targets(self):
        return [d(0.5) for d in self.dends]


# ------------------------------------------------------------------- tests
def t_spontaneous(cell):
    r = clamp(cell, [], tstop=3000)
    f = rate(r["spikes"], 1000, 3000)
    cv = isi_cv(r["spikes"], 1000, 3000)
    ok = in_range(f, 1.0, 5.0) and in_range(cv, 0.0, 0.3)
    return Result(ok, f"spontaneous {fmt(f, ' Hz')}, ISI CV {fmt(cv)}",
                  [("no input", r["t"], r["v"])])


def t_shape(cell):
    r = clamp(cell, [], tstop=3000)
    s = r["spikes"][r["spikes"] > 1000]
    if len(s) < 2:
        return Result(False, "too few spikes to measure", [("no input", r["t"], r["v"])])
    w = np.mean([spike_width(r["t"], r["v"], st) for st in s[:5]])
    base_v = np.percentile(r["v"][r["t"] > 1000], 50)
    ahp = np.mean([ahp_depth(r["t"], r["v"], st, base_v) for st in s[:5]])
    ok = in_range(w, 0.8, 4.0) and in_range(ahp, -30, -4)
    i0 = np.searchsorted(r["t"], s[1] - 20); i1 = np.searchsorted(r["t"], s[1] + 120)
    return Result(ok, f"spike width {fmt(w, ' ms')}, AHP {fmt(ahp, ' mV')} below the inter-spike level",
                  [("one spike", r["t"][i0:i1] - s[1], r["v"][i0:i1])])


def t_drive(cell):
    r = clamp(cell, [(500, 1500, 0.15)], tstop=2200)
    f = rate(r["spikes"], 700, 2000)
    ok = in_range(f, 5.0, 15.0)
    return Result(ok, f"0.15 nA drive: {fmt(f, ' Hz')} (slow cells cannot fire fast)",
                  [("+0.15 nA", r["t"], r["v"])])


def t_sag_rebound(cell):
    r = clamp(cell, [(500, 800, -0.12)], tstop=1900)
    t, v = r["t"], r["v"]
    early = min_v(t, v, 520, 620)          # peak hyperpolarisation
    late = mean_v(t, v, 1200, 1290)        # after the h-current has pulled it back
    sag = late - early
    reb = np.sum((r["spikes"] > 1300) & (r["spikes"] < 1500))
    spont = rate(r["spikes"], 0, 500)
    ok = sag > 2.0 and reb >= 1
    return Result(ok, f"sag {fmt(sag, ' mV')}, {reb} rebound spikes within 200 ms of release",
                  [("-0.12 nA step", t, v)])


def t_block_recovery(cell):
    """A strong input drives the cell into depolarisation block; once the
    input stops the cell must come out of it and pace again."""
    r = clamp(cell, [(1000, 2000, 0.4)], tstop=6000)
    during = rate(r["spikes"], 1500, 2000)
    after = rate(r["spikes"], 4000, 6000)
    ok = in_range(after, 1.0, 6.0)
    return Result(ok, f"{fmt(during, ' Hz')} at the end of a 1 s, 0.4 nA step (block), {fmt(after, ' Hz')} 2-4 s after it",
                  [("+0.4 nA for 1 s", r["t"], r["v"])])


TESTS = [
    Test("spontaneous pacemaking", t_spontaneous, "1-5 Hz, ISI CV < 0.3"),
    Test("spike shape", t_shape, "width 0.8-4 ms, AHP 4-30 mV below the inter-spike level"),
    Test("limited maximum rate", t_drive, "5-15 Hz with 0.15 nA"),
    Test("sag and rebound", t_sag_rebound, "sag > 2 mV, at least 1 rebound spike"),
    Test("recovers from depolarisation block", t_block_recovery, "pacing again at 1-6 Hz within 2 s of a strong step ending"),
]
