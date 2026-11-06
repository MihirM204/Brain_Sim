"""
Cerebellum: one hemisphere's cerebellar cortex, deep nucleus and inferior
olive, 1,276 cells (config.json "cerebellum").

Populations and circuit (mossy fibre -> granule -> parallel fibre ->
Purkinje -> deep nucleus; climbing fibre from the olive):
- mossy fibres (generated; from the pontine nuclei of the opposite side)
  -> granule cells (4 each; a granule fires only to coincident inputs),
  -> Golgi cells, -> deep nuclear cells (collaterals)
- granule (parallel fibres) -> Purkinje spiny dendrites, basket, Golgi
- Golgi -> granule (feedback inhibition keeps the granule layer sparse)
- basket -> Purkinje soma (feed-forward inhibition)
- Purkinje -> deep nuclear cells (the cortex's only output, inhibitory)
- olive -> Purkinje climbing fibre (one olive cell per 1-2 Purkinje cells;
  a 20-synapse input on the proximal dendrites -> complex spike)
- deep nuclear -> output (to the opposite-side motor thalamus)

Olive note: on its own the olive cell either runs a 9 Hz Ca-spike rhythm
or is silent (no stable subthreshold oscillation without gap junctions),
so here its T current is reduced and it relays a generated ~1 Hz "error"
train one-for-one, which is what the climbing fibres carry in vivo.

Signature tests (design doc):
- Purkinje simple spikes at 30-100 Hz, complex spikes at about 1 Hz,
  each complex spike a burst of spikelets followed by a pause
- the granule layer stays sparse under mossy drive (Golgi feedback)
- deep nuclear cells fire 10-60 Hz, are suppressed when the Purkinje
  cells fire harder (a parallel-fibre volley), and rebound afterwards
"""
import numpy as np
from neuron import h

from brain.cells import granule, golgi, purkinje, deep_nuclear, olive, basket
from brain.regions.base import Region
from brain.testing import Test, Result, fmt


def build(threads=None, seed=None, tstop=4000.0, mossy_rate_fn=None, error_rate=1.0, generated=True):
    """generated=False leaves the "mossy" port (pontine input) for the connectome."""
    r = Region("cerebellum", seed=seed, threads=threads, box=(400, 400, 200))
    n = lambda k: r.count("cerebellum", k)
    gr = r.pop("granule", granule.Cell, n("granule"))
    go = r.pop("golgi", golgi.Cell, n("golgi"))
    pk = r.pop("purkinje", purkinje.Cell, n("purkinje"))
    dn = r.pop("deep_nuclear", deep_nuclear.Cell, n("deep_nuclear"))
    io = r.pop("olive", olive.Cell, n("olive"))
    bk = r.pop("basket", basket.Cell, n("basket"))
    for c in io.cells:                       # quiet regime: relay of error input
        for s in c.all:
            for seg in s:
                seg.it.gcabar *= 0.3

    # mossy fibres: 200 generated trains following a rate pattern
    if mossy_rate_fn is None:
        def mossy_rate_fn(t):
            return 40.0 if (t // 500) % 2 == 1 else 15.0
    r.mossy_rate_fn = mossy_rate_fn
    r.port("mossy", gr, w=0.00035, k=4, delay=1.0, label="mossy->granule")
    r.port("mossy", go, w=0.0005, k=10, delay=1.0, label="mossy->golgi")
    r.port("mossy", dn, w=0.0005, k=8, delay=1.0, label="mossy->deep_nuclear")
    if generated:
        mossy = [r.spike_source(Region.modulated_times(r.rng, mossy_rate_fn, 0, tstop)) for _ in range(200)]
        r.feed("mossy", mossy)

    # parallel fibres
    r.connect(gr, pk, k=300, w=0.0002, delay=(1.0, 3.0), target="exc", label="parallel->purkinje")
    r.connect(gr, bk, k=40, w=0.0005, delay=(1.0, 3.0), label="parallel->basket")
    r.connect(gr, go, k=100, w=0.0002, delay=(1.0, 3.0), label="parallel->golgi")
    # inhibition
    r.connect(go, gr, k=6, w=0.002, delay=1.0, label="golgi->granule")
    r.connect(bk, pk, k=12, w=0.002, delay=1.0, label="basket->purkinje")
    r.connect(pk, dn, k=8, w=0.008, delay=1.5, erev=-80.0, label="purkinje->deep_nuclear")   # deep reversal: the model cell sits at -73 mV between spikes
    # climbing fibres: each olive cell to 1-2 Purkinje cells, 6 strong synapses
    def cf(seg):
        s = h.Exp2Syn(seg)
        s.tau1, s.tau2, s.e = 0.5, 5.0, 0.0
        return s
    for j, c in enumerate(pk.cells):
        src = io.cells[j % io.n]
        for seg in c.climbing_fibre_targets():
            s = cf(seg)
            nc = h.NetCon(src.soma(0.5)._ref_v, s, sec=src.soma)
            nc.threshold, nc.weight[0], nc.delay = -20, 0.1, 3.0
            c.attach(s, nc)
    r.n_syn["olive->purkinje"] = pk.n * 6
    # error signal into the olive (generated, ~1 Hz per cell)
    err = [r.spike_source(Region.poisson_times(r.rng, error_rate, 0, tstop)) for _ in range(io.n)]
    r.drive(io, err, w=0.01, k=1, delay=1.0, label="error->olive")
    # background noise
    r.poisson(pk, rate=20.0, w=0.001, label="noise->purkinje")
    r.poisson(dn, rate=20.0, w=0.001, label="noise->deep_nuclear")
    r.poisson(go, rate=10.0, w=0.0005, label="noise->golgi")
    return r


# ------------------------------------------------------------------ tests

def _complex_spikes(pk, io, t0, t1):
    """For each olive spike, count Purkinje spikes of its targets within
    15 ms (spikelets) and in the following 15-80 ms (pause)."""
    pt, pid = pk.spikes(t0, t1)
    ot, oid = io.spikes(t0, t1)
    spikelets, pauses, n = [], [], 0
    for t, i in zip(ot, oid):
        for j in range(pk.n):
            if j % io.n != i:
                continue
            s = pt[pid == j]
            spikelets.append(np.sum((s > t + 3) & (s < t + 18)))
            pauses.append(np.sum((s > t + 18) & (s < t + 80)))
            n += 1
    return len(ot) / io.n / ((t1 - t0) / 1000.0), np.mean(spikelets) if n else np.nan, np.mean(pauses) if n else np.nan


def t_purkinje(build):
    r = build(tstop=4000)
    r.run(4000)
    pk, io = r.pops["purkinje"], r.pops["olive"]
    good, s = r.health(pk, 500, 4000, lo=30, hi=100)
    cs_rate, spikelets, pause = _complex_spikes(pk, io, 500, 4000)
    base_in_62 = s["mean"] * 0.062               # expected simple spikes in a 62 ms window
    ok = good and 0.3 <= cs_rate <= 3 and spikelets >= 2 and pause < 0.6 * base_in_62
    t, ids = pk.spikes(500, 4000)
    ot, oid = io.spikes(500, 4000)
    v = pk.v_rec.get(0)
    return Result(ok, f"Purkinje {s['mean']:.0f} Hz simple spikes (CV {s['cv']:.2f}); complex spikes {fmt(cs_rate, ' Hz')}, {fmt(spikelets)} spikelets each, then {fmt(pause)} spikes in 62 ms (normal {fmt(base_in_62)})",
                  [("raster:Purkinje cells", t, ids), ("raster:olive cells (climbing fibres)", ot, oid)])


def t_granule_sparse(build):
    r = build(tstop=3000)
    r.run(3000)
    gr, go = r.pops["granule"], r.pops["golgi"]
    rg = gr.rates(500, 3000)
    good_go, sg = r.health(go, 500, 3000, lo=2, hi=60)
    frac_active = np.mean(rg > 2)
    ok = 0.5 <= rg.mean() <= 25 and rg.max() < 150 and good_go
    t, ids = gr.spikes(500, 3000)
    edges, rate = gr.rate_trace(500, 3000, 50)
    return Result(ok, f"granule mean {fmt(rg.mean(), ' Hz')} (max {rg.max():.0f}), {100 * frac_active:.0f}% above 2 Hz; Golgi {sg['mean']:.1f} Hz",
                  [("raster:granule cells (1 in 4 shown)", t[ids % 4 == 0], ids[ids % 4 == 0]), ("rate:granule population rate", edges, rate)])


def t_deep_nuclear(build):
    r = build(tstop=3000)
    # a 300 ms parallel-fibre volley straight onto the Purkinje dendrites
    pk, dn = r.pops["purkinje"], r.pops["deep_nuclear"]
    volley = [r.spike_source(Region.poisson_times(r.rng, 200.0, 1500, 1800)) for _ in range(60)]
    r.drive(pk, volley, w=0.0008, k=20, delay=1.0, target="exc", label="volley->purkinje")
    r.run(3000)
    good, s = r.health(dn, 500, 1500, lo=5, hi=60)
    before = dn.rates(800, 1500).mean()
    during = dn.rates(1550, 1800).mean()
    after = dn.rates(1800, 2000).mean()
    pk_before, pk_during = pk.rates(800, 1500).mean(), pk.rates(1550, 1800).mean()
    ok = good and pk_during > 1.3 * pk_before and during < 0.6 * before and after > 1.2 * during
    t, ids = dn.spikes(500, 3000)
    e1, r1 = pk.rate_trace(500, 3000, 50)
    e2, r2 = dn.rate_trace(500, 3000, 50)
    return Result(ok, f"deep nuclear {before:.0f} Hz before, {during:.0f} Hz during the Purkinje volley (Purkinje {pk_before:.0f} -> {pk_during:.0f} Hz), {after:.0f} Hz in the 200 ms after",
                  [("raster:deep nuclear cells (Purkinje volley 1500-1800 ms)", t, ids), ("rate:Purkinje rate", e1, r1), ("rate:deep nuclear rate", e2, r2)])


TESTS = [
    Test("Purkinje simple and complex spikes", t_purkinje, "30-100 Hz simple spikes; complex spikes 0.3-3 Hz with >= 2 spikelets and a pause"),
    Test("granule layer stays sparse", t_granule_sparse, "granule mean 0.5-25 Hz, no cell > 150 Hz; Golgi 2-60 Hz"),
    Test("deep nuclei suppressed by Purkinje volley, then rebound", t_deep_nuclear, "5-60 Hz; Purkinje > 1.3x during the volley; deep nuclei < 0.6x; rebound > 1.2x the suppressed rate"),
]
