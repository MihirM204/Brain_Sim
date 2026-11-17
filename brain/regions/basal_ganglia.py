"""
Basal ganglia: one hemisphere's striatum, pallidum and subthalamic
nucleus, 700 cells (config.json "basal_ganglia"). Selects which cortical
"candidate action" gets through to the motor thalamus.

Populations and circuit, organised in N_CHANNELS parallel channels (each
a candidate action: a group of D1 and D2 cells converging on their own
GPe and GPi cells):
- cortex layer 5 (generated) -> D1 and D2 medium spiny neurons, fast-
  spiking interneurons, and STN (hyperdirect path)
- fast-spiking -> MSN (feed-forward inhibition); MSN -> MSN (lateral)
- direct path:   D1 -> GPi                     (releases the thalamus)
- indirect path: D2 -> GPe -> STN -> GPi       (holds it back)
- GPe -> GPi, GPe -> GPe; STN -> GPe (the STN-GPe loop)
- GPi -> output (to the motor and mediodorsal thalamus)
- dopamine (from the brainstem) boosts cortical input to D1 cells and
  damps it to D2 cells; here a build parameter, later the Modulator.

Signature tests (design doc):
- at rest the striatum is near-silent and GPi fires steadily at 40-90 Hz
- driving one channel's D1 cells pauses that channel's GPi output
  (direct path) while the other channels keep firing
- driving one channel's D2 cells raises GPi output (indirect path)
- removing dopamine raises GPi output and weakens the direct-path pause
  (the circuit signature of Parkinson's disease)
"""
import numpy as np
from neuron import h

from brain.cells import msn, striatal_fs, pallidal, stn
from brain.regions.base import Region
from brain.testing import Test, Result, fmt

N_CHANNELS = 3
TS_W = (0.006, 0.0015, 0.0)      # thalamostriatal weight onto D1, D2, FS cells (intralaminar input favours the projection cells)
D1_GAIN = lambda da: 0.5 + 0.5 * da          # dopamine boosts cortex->D1 ...
D2_GAIN = lambda da: 1.6 - 0.6 * da          # ... and damps cortex->D2
D2_BIAS = lambda da: 0.25 * max(0.0, 1.0 - da)   # nA; D2 cells are more excitable without dopamine
LAT_W, LAT_K = 0.024, 12      # (0.006 until 17 Nov 2026: with the loops parallel, x4 gives the competition a loop gain
                               # above 1, so the two action channels separate: in-brain probes, README item 23)
                               # D1 -> D1 collateral inhibition between channels: competing actions suppress each other
PARALLEL_LOOPS = True          # (on from 17 Nov 2026, README item 23) True: the motor loop (channels 0 and 2) and the non-motor loop (channel 1) are separate
                               # parallel circuits (review 17 Nov 2026, 18:20): D1 -> D1 inhibition only between the two
                               # action channels, and prefrontal L5 reaches channel 1 only (connectome filter in
                               # assembly.Brain). False = one competition among all three channels (until accepted)
                              # (0.012 until 14 Nov 2026; halving it gave the steepest psychometric curve, PLAN step 2c)
# in-brain input balance (PLAN step 2, 14 Nov 2026): the go cue should gate and cortex choose. Chosen from
# the gate map (results/bench_gatemap_nmda0.3.txt): go cue alone 1.4 Hz, cortex alone 0.4 Hz, both 16.6 Hz,
# rest D1 / D2 0.17 / 0.07 Hz. Before: x1, x1, AMPA only (go cue 91% of the D1 drive, go cue alone 43 Hz)
# 16 Nov 2026 (PLAN S-A, README item 19): with the measured sensory input the gate was re-picked by its function
# (psychometric, ITI 600): ctx 0.875 / go 0.2 gives no premature actions, c=0 35/52%, none 12%, c=0.4 88%,
# c=0.8 100%, rest D1/D2 0.66/0.76 Hz, and bench learning 87/79/96% (3 seeds) with no-action feedback off
CTX_MSN_SCALE = 0.875  # (0.75 until 16 Nov 2026) factor on the wired cortex -> D1/D2 weights (the region's own generated test input keeps its calibration)
TS_SCALE = 0.3        # factor on the thalamostriatal (go-cue) weights (0.2 until 17 Nov 2026; 0.3 lifts the clean
                      # winner from 14 to 18.5 Hz in the full brain, rest stays < 2 Hz)
NMDA_RATIO = 0.3      # NMDA:AMPA on cortex -> D1/D2 synapses (AmpaNmdaSTDP, STDP off); 0 = AMPA only


def _cortex_syn():
    """Synapse factory for cortex -> MSN: AMPA + Mg-blocked NMDA when NMDA_RATIO > 0."""
    if NMDA_RATIO <= 0:
        return None
    def make(seg):
        sy = h.AmpaNmdaSTDP(seg)
        sy.nmda_ratio, sy.learn, sy.mg = NMDA_RATIO, 0, 1.0
        return sy
    return make


def build(threads=None, seed=None, tstop=3000.0, dopamine=1.0, drive=None, generated=True, lateral=1.0, fs_cortex_w=0.001, d2_cortex=1.0,
          fs_msn_w=0.002):
    """drive: list of (kind, channel, t_on, t_off, rate) cortical drives,
    kind "D1" or "D2" (which MSN population of that channel is driven).
    generated=False leaves the ports "cortex" (striatum) and "hyperdirect" (STN)
    for the connectome; r.set_dopamine(level) rescales the dopamine-dependent
    weights during a run."""
    r = Region("basal_ganglia", seed=seed, threads=threads, box=(400, 400, 200))
    n = lambda k: r.count("basal_ganglia", k)
    d1 = r.pop("msn_d1", msn.Cell, n("msn_d1"), subtype="D1")
    d2 = r.pop("msn_d2", msn.Cell, n("msn_d2"), subtype="D2")
    fs = r.pop("striatal_fs", striatal_fs.Cell, n("striatal_fs"))
    gpe = r.pop("gpe", pallidal.Cell, n("gpe"), subtype="GPe")
    gpi = r.pop("gpi", pallidal.Cell, n("gpi"), subtype="GPi")
    st = r.pop("stn", stn.Cell, n("stn"))
    r.channels = [{p.name: np.array_split(np.arange(p.n), N_CHANNELS)[c] for p in (d1, d2, gpe, gpi, st)}
                  for c in range(N_CHANNELS)]

    # cortical input: 300 generated layer-5 trains at a low background rate,
    # plus "candidate action" drives onto one channel's D1 or D2 cells
    w_d1 = 0.003 * D1_GAIN(dopamine)      # dopamine boosts D1 input ...
    w_d2 = 0.003 * D2_GAIN(dopamine) * d2_cortex   # ... and damps D2 input (d2_cortex: extra factor on it)
    # dopamine also keeps D2 cells quiet: without it they are more excitable and
    # fire to background cortical input (the Parkinsonian "indirect-path overdrive")
    r.d2_bias = []
    for c in d2.cells:
        ic = h.IClamp(c.soma(0.5))
        ic.delay, ic.dur, ic.amp = 0, 1e9, D2_BIAS(dopamine)
        c.attach(ic)
        r.d2_bias.append(ic)
    # every striatal cell keeps its calibrated cortical fan-in (30 per MSN, 20 per
    # FS cell) however many cortical areas reach it: the fan-in is a total shared
    # between the pathways reaching that cell (shared=True). Without it the FS
    # cells, which sit outside the channels and so receive every pathway, got
    # ~120 inputs in the full brain and smothered the D1 cells, and the MSN drive
    # changed 3x between a motor-only build and the full brain
    cs = 1.0 if generated else CTX_MSN_SCALE
    r.port("cortex", d1, w=w_d1 * cs, k=30, delay=3.0, label="cortex->d1", shared=True, syn=_cortex_syn())
    r.port("cortex", d2, w=w_d2 * cs, k=30, delay=3.0, label="cortex->d2", shared=True, syn=_cortex_syn())
    r.port("cortex", fs, w=fs_cortex_w, k=20, delay=3.0, label="cortex->fs", shared=True)
    r.port("hyperdirect", st, w=0.0005, k=10, delay=2.0, label="cortex->stn (hyperdirect)")
    # thalamostriatal input (intralaminar thalamus): salient events, such as a
    # cue to act, reach every channel of the striatum directly
    r.port("thalamostriatal", d1, w=TS_W[0] * TS_SCALE, k=10, delay=2.0, label="thalamus->d1")
    r.port("thalamostriatal", d2, w=TS_W[1] * TS_SCALE, k=10, delay=2.0, label="thalamus->d2")
    if TS_W[2] > 0:
        r.port("thalamostriatal", fs, w=TS_W[2] * TS_SCALE, k=10, delay=2.0, label="thalamus->fs")
    if generated:
        cortex = [r.spike_source(Region.poisson_times(r.rng, 4.0, 0, tstop)) for _ in range(300)]
        r.feed("cortex", cortex)
        r.feed("hyperdirect", cortex)
    r.dopamine = dopamine

    r.da_now = dopamine

    def set_dopamine(level):
        """Rescale the dopamine-dependent cortical input to D1 and D2 cells and
        the D2 bias to a new level. Weights are multiplied by the change in
        gain, so changes made by learning (plasticity.py) are kept; this
        covers both generated (feed) and wired (connectome) cortical input."""
        level = max(0.0, float(level))
        g1 = D1_GAIN(level) / D1_GAIN(r.da_now)
        g2 = D2_GAIN(level) / D2_GAIN(r.da_now)
        r.da_now = level
        for label, ncs in r.ncs.items():
            if label in ("cortex->d1", "cortex->d2"):
                g = g1 if label.endswith("d1") else g2
                for nc in ncs:
                    nc.weight[0] *= g
            elif label.endswith("basal_ganglia:cortex"):
                for nc, m in zip(ncs, r.nc_meta.get(label, [])):
                    if m[2].name == "msn_d1":
                        nc.weight[0] *= g1
                    elif m[2].name == "msn_d2":
                        nc.weight[0] *= g2
        for ic in r.d2_bias:
            ic.amp = D2_BIAS(level)
    r.set_dopamine = set_dopamine
    for kind, ch, t_on, t_off, rate in (drive or []):
        pop, w = (d1, w_d1) if kind == "D1" else (d2, w_d2)
        act = [r.spike_source(Region.poisson_times(r.rng, rate, t_on, t_off)) for _ in range(60)]
        r.drive(pop, act, w=w, k=30, delay=3.0, post_idx=r.channels[ch][pop.name], label=f"action->{kind} ch{ch}")

    # striatal circuit
    r.connect(fs, d1, k=6, w=fs_msn_w, delay=1.0, label="fs->d1")
    r.connect(fs, d2, k=6, w=fs_msn_w, delay=1.0, label="fs->d2")
    for a in (d1, d2):
        for b in (d1, d2):
            r.connect(a, b, k=6, w=0.0003, delay=1.0, label="msn->msn")
    # action selection in the striatum: the D1 cells of each channel inhibit the
    # D1 cells of the other channels (MSN collaterals reach across channels), so
    # when a go cue excites every channel, the one that gets ahead silences the
    # rest and only the chosen channel's D1 cells stay active
    if lateral > 0:
        compete = (0, 2) if PARALLEL_LOOPS else tuple(range(len(r.channels)))
        for i, ch in enumerate(r.channels):
            if i not in compete:
                continue
            others = np.concatenate([o["msn_d1"] for j, o in enumerate(r.channels) if j != i and j in compete])
            r.connect(d1, d1, k=LAT_K, w=LAT_W * lateral, delay=1.0, pre_idx=ch["msn_d1"], post_idx=others,
                      label="d1->d1 (other channels)")
    # direct and indirect paths, channel by channel
    for ch in r.channels:
        r.connect(d1, gpi, k=24, w=0.015, delay=3.0, erev=-80.0, pre_idx=ch["msn_d1"], post_idx=ch["gpi"], label="d1->gpi (direct)")
        r.connect(d2, gpe, k=24, w=0.015, delay=3.0, erev=-80.0, pre_idx=ch["msn_d2"], post_idx=ch["gpe"], label="d2->gpe (indirect)")
        r.connect(gpe, st, k=6, w=0.001, delay=2.0, erev=-80.0, pre_idx=ch["gpe"], post_idx=ch["stn"], label="gpe->stn")
        r.connect(gpe, gpi, k=4, w=0.001, delay=2.0, erev=-80.0, pre_idx=ch["gpe"], post_idx=ch["gpi"], label="gpe->gpi")
        r.connect(st, gpe, k=6, w=0.0008, delay=2.0, pre_idx=ch["stn"], post_idx=ch["gpe"], label="stn->gpe")
    r.connect(st, gpi, k=10, w=0.004, delay=2.0, label="stn->gpi (diffuse)")
    r.connect(gpe, gpe, k=3, w=0.0005, delay=1.0, erev=-80.0, label="gpe->gpe")
    for p in (gpe, gpi, st):
        r.poisson(p, rate=20.0, w=0.0005, label="noise")
    return r


# ------------------------------------------------------------------ tests

def _ch_rate(r, pop, ch, t0, t1):
    return r.pops[pop].rates(t0, t1)[r.channels[ch][pop]].mean()


def t_rest(build):
    r = build(tstop=2500)
    r.run(2500)
    g1, s1 = r.health(r.pops["msn_d1"], 500, 2500, lo=0, hi=2)
    g2, s2 = r.health(r.pops["msn_d2"], 500, 2500, lo=0, hi=2)
    gi, si = r.health(r.pops["gpi"], 500, 2500, lo=40, hi=90)
    ge, se = r.health(r.pops["gpe"], 500, 2500, lo=15, hi=70)
    gs, ss = r.health(r.pops["stn"], 500, 2500, lo=5, hi=50)
    ok = g1 and g2 and gi and ge and gs
    tr = []
    for name in ("msn_d1", "gpe", "stn", "gpi"):
        t, ids = r.pops[name].spikes(500, 2500)
        tr.append((f"raster:{name}", t, ids))
    return Result(ok, f"striatum D1 {s1['mean']:.2f} Hz, D2 {s2['mean']:.2f} Hz; GPe {se['mean']:.0f} Hz; STN {ss['mean']:.0f} Hz; GPi {si['mean']:.0f} Hz (CV {si['cv']:.2f})", tr)


def t_direct(build):
    r = build(tstop=3000, drive=[("D1", 0, 1200, 2000, 25.0)])
    r.run(3000)
    d1_on = _ch_rate(r, "msn_d1", 0, 1300, 2000)
    gpi_before = _ch_rate(r, "gpi", 0, 500, 1200)
    gpi_on = _ch_rate(r, "gpi", 0, 1300, 2000)
    gpi_other = np.mean([_ch_rate(r, "gpi", c, 1300, 2000) for c in (1, 2)])
    gpi_other_before = np.mean([_ch_rate(r, "gpi", c, 500, 1200) for c in (1, 2)])
    ok = d1_on > 2 and gpi_on < 0.5 * gpi_before and gpi_other > 0.7 * gpi_other_before
    tr = []
    for name in ("msn_d1", "gpi"):
        t, ids = r.pops[name].spikes(500, 3000)
        tr.append((f"raster:{name} (channel 0 = lowest third; drive 1200-2000 ms)", t, ids))
    e, rt = r.pops["gpi"].rate_trace(500, 3000, 50)
    tr.append(("rate:GPi population rate", e, rt))
    return Result(ok, f"channel-0 D1 cells {d1_on:.1f} Hz under drive; their GPi {gpi_before:.0f} -> {gpi_on:.0f} Hz; other channels' GPi {gpi_other_before:.0f} -> {gpi_other:.0f} Hz", tr)


def t_indirect(build):
    r = build(tstop=3000, drive=[("D2", 0, 1200, 2000, 25.0)])
    r.run(3000)
    d2_on = _ch_rate(r, "msn_d2", 0, 1300, 2000)
    gpe_before, gpe_on = _ch_rate(r, "gpe", 0, 500, 1200), _ch_rate(r, "gpe", 0, 1300, 2000)
    stn_before, stn_on = _ch_rate(r, "stn", 0, 500, 1200), _ch_rate(r, "stn", 0, 1300, 2000)
    gpi_before = r.pops["gpi"].rates(500, 1200).mean()
    gpi_on = r.pops["gpi"].rates(1300, 2000).mean()
    ok = d2_on > 2 and gpe_on < 0.75 * gpe_before and stn_on > 1.2 * stn_before and gpi_on > 1.1 * gpi_before
    tr = []
    for name in ("gpe", "stn", "gpi"):
        t, ids = r.pops[name].spikes(500, 3000)
        tr.append((f"raster:{name} (D2 channel-0 drive 1200-2000 ms)", t, ids))
    return Result(ok, f"channel-0 D2 cells {d2_on:.1f} Hz; GPe {gpe_before:.0f} -> {gpe_on:.0f} Hz; STN {stn_before:.0f} -> {stn_on:.0f} Hz; GPi (all) {gpi_before:.0f} -> {gpi_on:.0f} Hz", tr)


def t_dopamine(build):
    out = {}
    for da in (1.0, 0.1):
        r = build(tstop=3000, dopamine=da, drive=[("D1", 0, 1200, 2000, 25.0)])
        r.run(3000)
        out[da] = dict(gpi=r.pops["gpi"].rates(500, 1200).mean(),
                       pause=_ch_rate(r, "gpi", 0, 1300, 2000) / max(_ch_rate(r, "gpi", 0, 500, 1200), 1e-6),
                       d2=r.pops["msn_d2"].rates(500, 1200).mean())
        e, rt = r.pops["gpi"].rate_trace(500, 3000, 50)
        out[da]["trace"] = (f"rate:GPi rate, dopamine {da} (D1 drive 1200-2000 ms)", e, rt)
    a, b = out[1.0], out[0.1]
    ok = b["gpi"] > 1.1 * a["gpi"] and b["pause"] > a["pause"]
    return Result(ok, f"GPi {a['gpi']:.0f} Hz with dopamine, {b['gpi']:.0f} Hz without; direct-path pause to {fmt(a['pause'])} of baseline with dopamine, {fmt(b['pause'])} without; D2 {a['d2']:.2f} -> {b['d2']:.2f} Hz",
                  [a["trace"], b["trace"]])


TESTS = [
    Test("resting state", t_rest, "striatum < 2 Hz; GPi 40-90 Hz; GPe 15-70 Hz; STN 5-50 Hz"),
    Test("direct path releases its channel", t_direct, "driven D1 > 2 Hz; that channel's GPi < 0.5x; other channels > 0.7x"),
    Test("indirect path holds back", t_indirect, "GPe < 0.75x (the STN-GPe loop re-excites it); STN > 1.2x; GPi > 1.1x"),
    Test("dopamine loss raises output, weakens release", t_dopamine, "GPi > 1.1x without dopamine; weaker pause"),
]
