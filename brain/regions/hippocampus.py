"""
Hippocampus: one hemisphere's dentate gyrus, CA3 and CA1, 680 cells
(config.json "hippocampus").

Populations and circuit (the trisynaptic loop):
- entorhinal input (generated; in the whole brain from association
  cortex) -> dentate granule cells (perforant path), -> CA3 and CA1
  distal dendrites (direct path), -> basket cells
- dentate -> CA3 (mossy fibres: few, very strong synapses)
- CA3 -> CA3 (recurrent collaterals, the autoassociative network)
- CA3 -> CA1 (Schaffer collaterals, onto the basal/proximal dendrites)
- basket cells: one group for the dentate and CA3, one for CA1 (feed-
  forward from the Schaffer input, feedback from CA1)
- cholinergic drive from the brainstem (here a build parameter) raises
  the excitability of the pyramidal cells, and brings with it the medial
  septum's rhythmic GABAergic input to the basket cells, which paces the
  theta rhythm (4-10 Hz); the CA3-basket loop on its own makes gamma
- CA1 -> output (to association and prefrontal cortex)

Signature tests (design doc):
- dentate stays sparse under entorhinal input (few cells, low rates);
  CA3 and CA1 fire at low rates; no runaway
- under cholinergic drive the population shows a 4-10 Hz theta rhythm
- CA1 output follows CA3: a stronger entorhinal input raises CA1 output
"""
import numpy as np
from neuron import h

from brain.cells import dentate, ca3, ca1, basket
from brain.regions.base import Region
from brain.testing import Test, Result, fmt

ACH_AMP = 0.1      # nA on CA3 cells at full cholinergic drive
THETA_HZ = 6.0      # septal pacemaker frequency
DENTATE_BIAS_SD = 0.03   # nA: spread of granule-cell excitability
DG_ACH = 0.15            # cholinergic depolarisation of granule cells, as a fraction of ACH_AMP


def build(threads=None, seed=None, tstop=3000.0, ec_rate_fn=None, acetylcholine=0.0, generated=True):
    """generated=False leaves the "entorhinal" port for the connectome.
    r.set_acetylcholine(level) changes the cholinergic state during a run."""
    r = Region("hippocampus", seed=seed, threads=threads, box=(500, 300, 200))
    n = lambda k: r.count("hippocampus", k)
    dg = r.pop("dentate", dentate.Cell, n("dentate"))
    # granule cells differ in excitability (DENTATE_BIAS_SD nA spread), so the
    # population is recruited gradually with input instead of all at once
    for c in dg.cells:
        ic = h.IClamp(c.soma(0.5))
        ic.delay, ic.dur, ic.amp = 0, 1e9, r.rng.normal(0.0, DENTATE_BIAS_SD)
        c.attach(ic)
    c3 = r.pop("ca3", ca3.Cell, n("ca3"))
    c1 = r.pop("ca1", ca1.Cell, n("ca1"))
    nb = n("basket")
    bk = r.pop("basket", basket.Cell, int(round(nb * 0.6)))          # dentate / CA3 interneurons
    bk1 = r.pop("basket_ca1", basket.Cell, nb - int(round(nb * 0.6)))  # CA1 interneurons

    # entorhinal input: 200 generated trains
    if ec_rate_fn is None:
        def ec_rate_fn(t):
            return 10.0
    r.ec_rate_fn = ec_rate_fn
    r.port("entorhinal", dg, w=0.0005, k=20, delay=3.0, label="entorhinal->dentate")
    r.port("entorhinal", c3, w=0.0003, k=10, delay=3.0, target="apical", label="entorhinal->ca3")
    r.port("entorhinal", c1, w=0.0004, k=10, delay=3.0, target="apical", label="entorhinal->ca1")
    r.port("entorhinal", bk, w=0.0005, k=6, delay=3.0, label="entorhinal->basket")
    r.port("entorhinal", bk1, w=0.0005, k=6, delay=3.0, label="entorhinal->basket_ca1")
    if generated:
        ec = [r.spike_source(Region.modulated_times(r.rng, ec_rate_fn, 0, tstop)) for _ in range(200)]
        r.feed("entorhinal", ec)
    # trisynaptic loop
    r.connect(dg, c3, k=4, w=0.02, delay=2.0, target="basal", label="mossy->ca3")
    r.connect(c3, c3, k=20, w=0.0004, delay=(1.5, 3.0), target="basal", label="ca3->ca3 (recurrent)")
    r.connect(c3, c1, k=30, w=0.0015, delay=(2.0, 4.0), target="basal", label="schaffer->ca1")
    # inhibition
    for p in (dg, c3):
        r.connect(bk, p, k=8, w=0.003, delay=1.0, label="basket->pyramids")
    r.connect(c3, bk, k=20, w=0.006, delay=1.0, label="ca3->basket")
    r.connect(bk, bk, k=6, w=0.001, delay=1.0, label="basket->basket")
    # CA1 has its own interneurons: feed-forward from the Schaffer input, feedback from CA1
    r.connect(bk1, c1, k=8, w=0.002, delay=1.0, label="basket_ca1->ca1")
    r.connect(c3, bk1, k=10, w=0.001, delay=2.5, label="schaffer->basket_ca1")
    r.connect(c1, bk1, k=15, w=0.002, delay=1.0, label="ca1->basket_ca1")
    r.connect(bk1, bk1, k=6, w=0.001, delay=1.0, label="basket_ca1->basket_ca1")
    # acetylcholine: depolarises pyramidal and basket cells (muscarinic
    # closure of K currents), which makes the CA3-basket loop oscillate
    r.ach_clamps = []          # (clamp, amplitude at acetylcholine = 1)
    for p, amp in ((c3, ACH_AMP), (c1, 0.3 * ACH_AMP), (bk, 0.4 * ACH_AMP), (bk1, 0.4 * ACH_AMP), (dg, DG_ACH * ACH_AMP)):
        for c in p.cells:
            ic = h.IClamp(c.soma(0.5))
            a1 = amp * (1 + 0.2 * r.rng.standard_normal())
            ic.delay, ic.dur, ic.amp = 0, 1e9, a1 * acetylcholine
            c.attach(ic)
            r.ach_clamps.append((ic, a1))
    # the medial septum: with cholinergic drive, its GABAergic cells fire
    # rhythmic bursts at theta frequency onto the basket cells, pacing the
    # whole network (Freund & Antal 1988)
    period = 1000.0 / THETA_HZ
    septal = []
    for _ in range(20):
        phase = r.rng.uniform(0, 15)
        times = [t0 + phase + k * 4.0 for t0 in np.arange(0, tstop, period) for k in range(3)]
        septal.append(r.spike_source(times))
    r.drive(bk, septal, w=0.02, kind="I", k=10, delay=1.0, label="septum->basket")
    r.drive(bk1, septal, w=0.02, kind="I", k=10, delay=1.0, label="septum->basket_ca1")

    def set_acetylcholine(level):
        for ic, a1 in r.ach_clamps:
            ic.amp = a1 * level
        r.scale_pathway("septum->basket", level)
        r.scale_pathway("septum->basket_ca1", level)
    r.set_acetylcholine = set_acetylcholine
    set_acetylcholine(acetylcholine)
    r.poisson(c3, rate=20.0, w=0.0003, label="noise")
    r.poisson(c1, rate=20.0, w=0.00015, label="noise")
    return r


# ------------------------------------------------------------------ tests

def _theta(pop, t0, t1):
    """Peak frequency in the theta band (3-12 Hz) and its power relative to
    the mean power over 2-60 Hz (so a gamma peak does not hide it)."""
    edges, rate = pop.rate_trace(t0, t1, 5.0)
    x = rate - rate.mean()
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    freqs = np.fft.rfftfreq(len(x), 0.005)
    wide = (freqs >= 2) & (freqs <= 60)
    theta = (freqs >= 3) & (freqs <= 12)
    f = freqs[theta][np.argmax(spec[theta])]
    ratio = spec[theta].max() / (spec[wide].mean() + 1e-12)
    return f, ratio, edges, rate


def t_sparse(build):
    r = build(tstop=3000)
    r.run(3000)
    rd = r.pops["dentate"].rates(500, 3000)
    g3, s3 = r.health(r.pops["ca3"], 500, 3000, lo=0.2, hi=15)
    g1, s1 = r.health(r.pops["ca1"], 500, 3000, lo=0.2, hi=15)
    gb, sb = r.health(r.pops["basket"], 500, 3000, lo=1, hi=80)
    gb1, sb1 = r.health(r.pops["basket_ca1"], 500, 3000, lo=1, hi=80)
    active = np.mean(rd > 1.0)
    ok = rd.mean() < 3 and active < 0.5 and g3 and g1 and gb and gb1
    tr = []
    for name in ("dentate", "ca3", "ca1", "basket", "basket_ca1"):
        t, ids = r.pops[name].spikes(500, 3000)
        tr.append((f"raster:{name}", t, ids))
    return Result(ok, f"dentate {fmt(rd.mean(), ' Hz')} ({100 * active:.0f}% of cells above 1 Hz); CA3 {s3['mean']:.1f} Hz; CA1 {s1['mean']:.1f} Hz; baskets {sb['mean']:.0f} / {sb1['mean']:.0f} Hz", tr)


def t_theta(build):
    out = {}
    for ach in (0.0, 1.0):
        r = build(tstop=3000, acetylcholine=ach)
        r.run(3000)
        f, ratio, edges, rate = _theta(r.pops["ca3"], 500, 3000)
        out[ach] = (f, ratio, edges, rate, r.pops["ca3"].rates(500, 3000).mean())
    f0, r0, e0, x0, m0 = out[0.0]
    f1, r1, e1, x1, m1 = out[1.0]
    ok = 4 <= f1 <= 10 and r1 > 5 and r1 > 1.5 * r0 and m1 < 30
    return Result(ok, f"with acetylcholine: CA3 theta at {fmt(f1, ' Hz')} (theta peak / mean power {fmt(r1)}, CA3 {m1:.1f} Hz); without: theta-band peak {fmt(f0, ' Hz')} (ratio {fmt(r0)})",
                  [("rate:CA3 population rate, no acetylcholine", e0, x0), ("rate:CA3 population rate, acetylcholine on", e1, x1)])


def t_throughput(build):
    def ec_rate_fn(t):
        return 30.0 if 1500 <= t < 2300 else 10.0
    r = build(tstop=3000, ec_rate_fn=ec_rate_fn)
    r.run(3000)
    dg, c3, c1 = r.pops["dentate"], r.pops["ca3"], r.pops["ca1"]
    b = {p.name: p.rates(700, 1500).mean() for p in (dg, c3, c1)}
    d = {p.name: p.rates(1600, 2300).mean() for p in (dg, c3, c1)}
    ok = (d["dentate"] > 1.3 * max(b["dentate"], 0.1) and d["ca3"] > 1.3 * max(b["ca3"], 0.1)
          and d["ca1"] > 1.2 * max(b["ca1"], 0.1) and d["ca1"] < 40 and d["dentate"] < 10)
    tr = []
    for p in (dg, c3, c1):
        e, rt = p.rate_trace(500, 3000, 50)
        tr.append((f"rate:{p.name} (entorhinal 10 -> 30 Hz at 1500-2300 ms)", e, rt))
    return Result(ok, "; ".join(f"{k} {b[k]:.1f} -> {d[k]:.1f} Hz" for k in ("dentate", "ca3", "ca1")), tr)


TESTS = [
    Test("sparse dentate, low-rate fields", t_sparse, "dentate < 3 Hz, < 50% of cells active; CA3/CA1 0.2-15 Hz; baskets 1-80 Hz"),
    Test("theta under cholinergic drive", t_theta, "theta 4-10 Hz with theta-band power ratio > 5 and > 1.5x the no-ACh value; CA3 < 30 Hz"),
    Test("stronger input passes through to CA1", t_throughput, "dentate and CA3 > 1.3x, CA1 > 1.2x (compressive) during stronger entorhinal input"),
]
