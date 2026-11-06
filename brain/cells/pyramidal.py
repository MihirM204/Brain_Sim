"""
Shared pyramidal-cell morphology and tests.

Pyramidal cells (hippocampal CA1/CA3, cortical layers 2/3, 5 and 6) share
a plan: a soma, an apical trunk rising to a tuft, several basal dendrites,
and an axon initial segment where the spike starts. The subclasses set
the sizes and the channel densities; this module builds the tree and
provides the tests that all pyramidal cells share (regular adapting
firing, sag, spike width, rate following drive).

Channel layout (after Mainen & Sejnowski 1996):
- soma and initial segment: Na, delayed-rectifier K, M-current, high-
  threshold Ca + Ca pool + SK (spike-frequency adaptation and the slow AHP)
- apical trunk: lower Na/K (back-propagation), h-current (sag), Ca
- tuft and basals: passive plus a little Ca and h
"""
import numpy as np

from brain.cells import base
from brain.testing import Result, clamp, rate, spike_width, mean_v, min_v, in_range, fmt


class Pyramidal(base.Cell):
    kind = "E"
    # morphology
    soma_diam = 20.0
    trunk_len, trunk_diam = 400.0, 3.0
    tuft_len, tuft_diam, n_tuft = 200.0, 1.5, 2
    basal_len, basal_diam, n_basal = 150.0, 1.5, 3
    # channel densities (S/cm2)
    g_na, g_kdr = 0.25, 0.06
    g_na_ais, g_kdr_ais = 1.0, 0.2
    g_na_dend, g_kdr_dend = 0.02, 0.01
    g_km, km_vhalf, km_tau = 0.003, -35.0, 300.0
    g_cal, cal_vhalf = 0.0003, -10.0
    cad_taur = 50.0
    g_kca, kca_kd, kca_tau = 0.0006, 0.001, 30.0
    g_ih_soma, g_ih_trunk, g_ih_tuft = 0.0001, 0.0003, 0.0006
    g_cal_dend = 0.0001
    g_pas, e_pas = 0.0001, -70.0
    ena, ek = 50, -85

    def build(self):
        soma = self.sec("soma", L=self.soma_diam, diam=self.soma_diam)
        self.ais = self.sec("ais", L=30, diam=1.2, parent=soma, loc=0.0, nseg=1)
        self.trunk = self.sec("trunk", L=self.trunk_len, diam=self.trunk_diam, parent=soma, loc=1.0)
        self.tuft = [self.sec(f"tuft{i}", L=self.tuft_len, diam=self.tuft_diam, parent=self.trunk, loc=1.0)
                     for i in range(self.n_tuft)]
        self.basal = [self.sec(f"basal{i}", L=self.basal_len, diam=self.basal_diam, parent=soma, loc=0.0)
                      for i in range(self.n_basal)]
        self.dendrites = [self.trunk] + self.tuft + self.basal

        for s in (soma, self.ais):
            ais = s is self.ais
            self.insert(s, "na", gnabar=self.g_na_ais if ais else self.g_na)
            self.insert(s, "kdr", gkbar=self.g_kdr_ais if ais else self.g_kdr)
            self.insert(s, "km", gkbar=self.g_km, vhalf=self.km_vhalf, taumax=self.km_tau)
            self.passive(s, g=self.g_pas, e=self.e_pas)
            s.ena, s.ek = self.ena, self.ek
        self.insert(soma, "cal", gcabar=self.g_cal, vhalf=self.cal_vhalf)
        self.insert(soma, "cad", taur=self.cad_taur)
        self.insert(soma, "kca", gkbar=self.g_kca, kd=self.kca_kd, tau=self.kca_tau)
        self.insert(soma, "ih", ghbar=self.g_ih_soma)

        for d in self.dendrites:
            self.passive(d, g=self.g_pas, e=self.e_pas)
            self.insert(d, "cal", gcabar=self.g_cal_dend, vhalf=self.cal_vhalf)
            self.insert(d, "cad", taur=self.cad_taur)
            self.insert(d, "kca", gkbar=self.g_kca / 3, kd=self.kca_kd, tau=self.kca_tau)
            d.ek = self.ek
        self.insert(self.trunk, "na", gnabar=self.g_na_dend)
        self.insert(self.trunk, "kdr", gkbar=self.g_kdr_dend)
        self.insert(self.trunk, "ih", ghbar=self.g_ih_trunk)
        self.trunk.ena = self.ena
        for d in self.tuft:
            self.insert(d, "ih", ghbar=self.g_ih_tuft)
        for d in self.basal:
            self.insert(d, "ih", ghbar=self.g_ih_soma)

    def exc_targets(self):
        return [self.trunk(x) for x in (0.3, 0.6, 0.9)] + [d(0.5) for d in self.tuft + self.basal]

    def inh_targets(self):
        return [self.soma(0.5), self.trunk(0.1)] + [d(0.2) for d in self.basal]

    def apical_targets(self):        # distal input (e.g. entorhinal, thalamic matrix, feedback)
        return [d(0.5) for d in self.tuft]

    def basal_targets(self):         # proximal input (e.g. CA3 to CA1, thalamic core to L4/L5)
        return [d(0.5) for d in self.basal] + [self.trunk(0.2)]


# ---------------------------------------------------------------- tests

def t_regular_adapting(cell, amp=0.3, lo=5, hi=60, adapt_min=1.3):
    r = clamp(cell, [(400, 800, amp)], tstop=1300)
    s = r["spikes"][(r["spikes"] > 400) & (r["spikes"] < 1200)]
    rest = np.median(r["v"][(r["t"] > 200) & (r["t"] < 400)])
    if len(s) < 4:
        return Result(False, f"rest {fmt(rest, ' mV')}; only {len(s)} spikes at {amp} nA", [(f"+{amp} nA", r["t"], r["v"])])
    isi = np.diff(s)
    adapt = isi[-2:].mean() / isi[0]
    w = spike_width(r["t"], r["v"], s[1])
    f = rate(r["spikes"], 500, 1200)
    ok = in_range(rest, -80, -60) and in_range(f, lo, hi) and adapt >= adapt_min and in_range(w, 0.35, 2.0)
    return Result(ok, f"rest {fmt(rest, ' mV')}; {amp} nA -> {fmt(f, ' Hz')}, adaptation {fmt(adapt)} (last/first interval), width {fmt(w, ' ms')}",
                  [(f"+{amp} nA", r["t"], r["v"])])


def t_sag(cell, amp=-0.3, sag_min=1.0):
    r = clamp(cell, [(400, 500, amp)], tstop=1200)
    t, v = r["t"], r["v"]
    sag = mean_v(t, v, 850, 895) - min_v(t, v, 405, 600)
    ok = sag > sag_min and len(r["spikes"][(r["spikes"] > 400) & (r["spikes"] < 900)]) == 0
    return Result(ok, f"sag {fmt(sag, ' mV')} during {amp} nA", [(f"{amp} nA", t, v)])


def t_drive(cell, amps=(0.2, 0.4, 0.8), max_rate=150):
    rates, traces = [], []
    for amp in amps:
        c = type(cell)()
        r = clamp(c, [(400, 800, amp)], tstop=1300)
        rates.append(rate(r["spikes"], 500, 1200))
        traces.append((f"{amp} nA", r["t"], r["v"]))
    ok = all(b > a for a, b in zip(rates, rates[1:])) and rates[-1] < max_rate and rates[0] > 0
    return Result(ok, "rate with drive: " + ", ".join(f"{a} nA -> {f:.0f} Hz" for a, f in zip(amps, rates)), traces)
