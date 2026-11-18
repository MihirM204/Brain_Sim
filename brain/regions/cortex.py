"""
Cortex: one cortical area of one hemisphere. The same builder serves the
four areas (sensory, association, prefrontal, motor); config.json gives
each its layer counts (prefrontal and motor have no layer 4, association
a thin one).

Populations and circuit (the canonical column):
- thalamic input (generated) -> layer 4 stellates and layer 6 (areas
  without layer 4: -> layer 2/3 and 5 basal dendrites)
- a second, "cortical" input (generated) -> layer 2/3 and 5 (feedforward
  from the area below, or feedback onto the apical tufts)
- L4 -> L2/3; L2/3 -> L2/3 (recurrent), L2/3 -> L5; L5 -> L5 (recurrent),
  L5 -> L6; L6 -> L4 and L6 -> thalamus (output); L5 -> output
- basket cells: driven by every layer, inhibit every soma (gamma, gain)
- Martinotti cells: driven by L2/3 and L5, inhibit the apical tufts
- callosal input (generated) -> L2/3

Signature tests (design doc):
- resting state: low, irregular firing in every layer, no runaway
- a thalamic volley spreads layer 4 -> 2/3 -> 5 (latency order); in areas
  without layer 4, input -> 2/3 -> 5
- association cortex responds to either of its two inputs and more to
  both together; motor cortex layer 5 output follows its drive;
  prefrontal cortex rests stably with its dense recurrent layer 2/3
"""
import numpy as np
from neuron import h

from brain.cells import l23_pyramidal, l4_stellate, l5_pyramidal, l6_pyramidal, basket, martinotti
from brain.regions.base import Region
from brain.testing import Test, Result, fmt

INH_DELAY = (0.5, 3.0)   # ms, spread of the delays in the pyramid-basket loop (a fixed 1 ms delay locks the column into a 25 Hz rhythm)
BIAS_SD = 0.02           # nA, spread of cell excitability
LAYERS = ("l4", "l23", "l5", "l6")
N_COLUMNS = 3            # the vertical pathway L4 -> L2/3 -> L5 -> L6 stays within a column (a third of
                         # each layer); horizontal (recurrent) connections and inhibition span the area
# per-area settings used wherever the area is built (region tests, loops, the brain); callers can
# override. Sensory cortex (PLAN step A, 14 Nov 2026): surround inhibition between columns (x4) and a
# strong within-column L2/3 -> L5 gain (8), so the stimulus column stands out in the layer-5 output
# that reaches the striatum (probe_sensory.py: L5 stimulus / other column 12.7 / 3.0 Hz, was 8.1 / 5.4
# at g_col 1.6). Before: g_col 1.6, set in assembly.py only (the region test ran at 1.0)
AREA_OPTS = {"sensory_cortex": {"g_col": 8.0, "g_surround": 4.0, "g_callosal": 8.0}}
# g_callosal 8 for sensory cortex (18 Nov 2026, PLAN S-E): its L2/3 fires ~3.4 Hz since the surround inhibition (11.3
# before), so the callosal drive was a third of what it was set for and the powered test found no coupling. One seed,
# 10 s, dt 0.05: mean L/R L2/3 cross-correlation without -0.004, with g 2 0.039, g 4 0.035, g 8 0.090; every layer in
# range; 8 is the smallest factor that lifts it by >= 3 x the powered test's SE (0.02). Other areas keep 1.
CELLS = {"l23": l23_pyramidal.Cell, "l4": l4_stellate.Cell, "l5": l5_pyramidal.Cell, "l6": l6_pyramidal.Cell}


def build(name="sensory_cortex", threads=None, seed=None, tstop=3000.0,
          thalamic_rate_fn=None, cortical_rate_fn=None, nmda=False, g_exc=0.25, g_inh=2.0, noise_rate=40.0, noise_w=0.004,
          generated=True, g_bb=1.0, g_pb=0.5, inh_tau=(8.0, 8.0), basket_noise=3.0, k_pb=12, g_mt=1.0, g_compete=2.0, g_col=None, g_callosal=None,
          g_surround=None, surround_from=("l23",), surround_mode="add"):
    """Asynchronous resting state: recurrent excitation (g_exc) and the
    pyramid->basket coupling (g_pb) are kept weak relative to a dense,
    balanced background (noise_rate), and the baskets get their own tonic
    drive (basket_noise) so they fire steadily instead of only on population
    volleys. With strong coupling the column locks into a 23 Hz rhythm
    (synchrony index 1.5); with these values it is 0.5-0.7.

    Ports (afferent pathways): "thalamus" (relay cells -> L4 or L2/3 + L5 basal, L6,
    baskets), "feedforward" (lower cortical area -> basal dendrites and baskets),
    "feedback" (higher area -> apical tufts), "callosal" (matching area of the
    other hemisphere -> L2/3), "hippocampal" (CA1 -> L2/3 and L5). generated=False
    leaves them all for the connectome."""
    area = AREA_OPTS.get(name, {})
    g_col = area.get("g_col", 1.0) if g_col is None else g_col
    g_surround = area.get("g_surround", 0.0) if g_surround is None else g_surround
    r = Region(name, seed=seed, threads=threads, box=(400, 400, 100))
    cfg_key = name if name in ("sensory_cortex", "association_cortex", "prefrontal_cortex", "motor_cortex") else "sensory_cortex"
    counts = {k: r.count(cfg_key, k) for k in ("l23", "l4", "l5", "l6", "basket", "martinotti")}
    pops = {k: r.pop(k, CELLS[k], counts[k]) for k in LAYERS if counts[k] > 0}
    bk = r.pop("basket", basket.Cell, counts["basket"])
    mt = r.pop("martinotti", martinotti.Cell, counts["martinotti"])
    r.layers = pops
    has_l4 = "l4" in pops

    # inputs
    r.thalamic_rate_fn = thalamic_rate_fn or (lambda t: 5.0)
    r.cortical_rate_fn = cortical_rate_fn or (lambda t: 5.0)
    if has_l4:
        r.port("thalamus", pops["l4"], w=0.0015, k=12, delay=2.0, label="thalamus->l4")
        r.port("thalamus", pops["l5"], w=0.0008, k=8, delay=2.0, target="basal", label="thalamus->l5")   # core thalamic axons also reach L5
    else:
        r.port("thalamus", pops["l23"], w=0.0012, k=10, delay=2.0, target="basal", label="thalamus->l23")
        r.port("thalamus", pops["l5"], w=0.0012, k=10, delay=2.0, target="basal", label="thalamus->l5")
    r.port("thalamus", pops["l6"], w=0.001, k=8, delay=2.0, label="thalamus->l6")
    r.port("thalamus", bk, w=0.0003, k=8, delay=2.0, label="thalamus->basket")
    # feedback from higher areas lands on the apical tufts
    r.port("feedback", pops["l23"], w=0.001, k=10, delay=3.0, target="apical", label="cortex->l23 apical")
    r.port("feedback", pops["l5"], w=0.001, k=10, delay=3.0, target="apical", label="cortex->l5 apical")
    # feedforward cortico-cortical input reaches the basal dendrites; much more
    # so in areas without a granular layer, where it is the main input
    wb, kb = (0.0012, 8) if not has_l4 else (0.0006, 6)
    r.port("feedforward", pops["l23"], w=wb, k=kb, delay=3.0, target="basal", label="cortex->l23 basal")
    r.port("feedforward", pops["l5"], w=wb, k=kb, delay=3.0, target="basal", label="cortex->l5 basal")
    r.port("feedforward", bk, w=0.0004, k=6, delay=3.0, label="cortex->basket")
    # corpus callosum: the matching area of the other side onto layer 2/3
    # callosal input; g_callosal (area option, default 1) scales it: prepared for PLAN S-E, where the powered test
    # found no coupling (0.7 SE) with sensory L2/3 at 3.2 Hz, a third of the rate the weights were set for
    gc_ = area.get("g_callosal", 1.0) if g_callosal is None else g_callosal
    r.port("callosal", pops["l23"], w=0.0006 * gc_, k=6, delay=(6.0, 10.0), target="basal", label="callosal->l23")
    r.port("callosal", bk, w=0.0003 * gc_, k=3, delay=(6.0, 10.0), label="callosal->basket")
    # hippocampal (CA1) return to association and prefrontal cortex
    r.port("hippocampal", pops["l23"], w=0.001, k=10, delay=(4.0, 8.0), target="basal", label="ca1->l23")
    r.port("hippocampal", pops["l5"], w=0.001, k=6, delay=(4.0, 8.0), target="basal", label="ca1->l5")
    if generated:
        th = [r.spike_source(Region.modulated_times(r.rng, r.thalamic_rate_fn, 0, tstop)) for _ in range(150)]
        cx = [r.spike_source(Region.modulated_times(r.rng, r.cortical_rate_fn, 0, tstop)) for _ in range(150)]
        r.feed("thalamus", th)
        r.feed("feedback", cx)
        r.feed("feedforward", cx)

    # excitatory column: the vertical (feedforward) pathway stays within its column
    def column(pre, post, **kw):
        cols_pre = np.array_split(np.arange(pre.n), N_COLUMNS)
        cols_post = np.array_split(np.arange(post.n), N_COLUMNS)
        for a, b in zip(cols_pre, cols_post):
            r.connect(pre, post, pre_idx=a, post_idx=b, **kw)

    if has_l4:
        column(pops["l4"], pops["l23"], k=15, w=0.0009, delay=(1.0, 2.0), target="basal", label="l4->l23")        # feedforward: not scaled with the recurrence
        r.connect(pops["l4"], pops["l4"], k=8, w=0.0006 * g_exc, delay=(1.0, 2.0), label="l4->l4")
        r.connect(pops["l6"], pops["l4"], k=6, w=0.0004 * g_exc, delay=(1.0, 2.0), label="l6->l4")
    if nmda:
        def nmda_syn(seg):
            sy = h.AmpaNmdaSTDP(seg)
            sy.nmda_ratio, sy.learn, sy.mg = 0.6, 0, 1.0
            return sy
        r.connect(pops["l23"], pops["l23"], k=20, w=0.0006 * g_exc, delay=(1.0, 3.0), target="basal", syn=nmda_syn, label="l23->l23 (AMPA+NMDA)")
    else:
        r.connect(pops["l23"], pops["l23"], k=20, w=0.0006 * g_exc, delay=(1.0, 3.0), target="basal", label="l23->l23")
    column(pops["l23"], pops["l5"], k=15, w=0.0006 * g_col, delay=(1.0, 2.0), target="basal", label="l23->l5")   # feedforward
    r.connect(pops["l5"], pops["l5"], k=10, w=0.0006 * g_exc, delay=(1.0, 3.0), target="basal", label="l5->l5")
    column(pops["l5"], pops["l6"], k=10, w=0.0008 * g_exc, delay=(1.0, 2.0), label="l5->l6")
    r.connect(pops["l6"], pops["l6"], k=6, w=0.0005 * g_exc, delay=(1.0, 2.0), label="l6->l6")
    # inhibition
    def gaba(seg):                      # GABA-A with a spread of decay times
        sy = h.Exp2Syn(seg)
        sy.tau1, sy.tau2, sy.e = 1.0, r.rng.uniform(*inh_tau), -75.0
        return sy
    own = g_surround > 0 and surround_mode == "own"
    for k, p in pops.items():
        r.connect(p, bk, k=k_pb, w=0.0012 * g_pb, delay=INH_DELAY, label="pyramids->basket")
        if own and k in ("l23", "l5"):
            # surround_mode "own": the same basket -> pyramid synapses (count, weight), but each
            # column's baskets inhibit their own column; the inhibition budget at rest is unchanged
            for pc, bc in zip(np.array_split(np.arange(p.n), N_COLUMNS), np.array_split(np.arange(bk.n), N_COLUMNS)):
                r.connect(bk, p, k=10, w=0.003 * g_inh, delay=INH_DELAY, syn=gaba, pre_idx=bc, post_idx=pc,
                          label="basket->pyramids")
        else:
            r.connect(bk, p, k=10, w=0.003 * g_inh, delay=INH_DELAY, syn=gaba, label="basket->pyramids")
    r.connect(bk, bk, k=6, w=0.0015 * g_bb, delay=INH_DELAY, label="basket->basket")
    if name == "motor_cortex" and g_compete > 0:
        # competing actions inhibit each other: layer-5 cells of one action
        # channel (half of the area) reach, through horizontal axons, the
        # basket cells sitting among the other channel, which inhibit it
        # (surround inhibition between motor representations). Ties between
        # the two channels then break into one winner.
        l5 = pops["l5"]
        h5 = np.array_split(np.arange(l5.n), 2)
        hb = np.array_split(np.arange(bk.n), 2)
        for a, b in ((0, 1), (1, 0)):
            r.connect(l5, bk, k=10, w=0.0015 * g_compete, delay=(1.0, 2.0), pre_idx=h5[a], post_idx=hb[b],
                      label="l5->basket (other channel)")
            r.connect(bk, l5, k=6, w=0.003 * g_inh * g_compete, delay=INH_DELAY, syn=gaba, pre_idx=hb[b],
                      post_idx=h5[b], label="basket->l5 (own channel)")
    if g_surround > 0:
        # surround inhibition between columns: pyramidal cells of one column (surround_from
        # layers) excite the basket cells sitting among the OTHER columns, and each column's
        # baskets inhibit their own column's L2/3 and L5. A driven column so suppresses its
        # neighbours, which sharpens the column contrast that reaches the striatum (PLAN step A)
        pcols = {k: np.array_split(np.arange(p.n), N_COLUMNS) for k, p in pops.items()}
        bcols = np.array_split(np.arange(bk.n), N_COLUMNS)
        for c in range(N_COLUMNS):
            others = np.concatenate([bcols[o] for o in range(N_COLUMNS) if o != c])
            for k in surround_from:
                r.connect(pops[k], bk, k=10, w=0.0015 * g_surround, delay=(1.0, 2.0), pre_idx=pcols[k][c],
                          post_idx=others, label="pyramids->basket (other columns)")
            if surround_mode == "add":      # extra own-column inhibition on top of the area-wide one
                for k in ("l23", "l5"):
                    r.connect(bk, pops[k], k=6, w=0.003 * g_inh * g_surround, delay=INH_DELAY, syn=gaba,
                              pre_idx=bcols[c], post_idx=pcols[k][c], label="basket->pyramids (own column)")
    # cells differ in excitability, so the column does not lock into one rhythm
    for p in list(pops.values()) + [bk]:
        for c in p.cells:
            ic = h.IClamp(c.soma(0.5))
            ic.delay, ic.dur, ic.amp = 0, 1e9, r.rng.normal(0.0, BIAS_SD)
            c.attach(ic)
    for k in ("l23", "l5"):
        r.connect(pops[k], mt, k=10, w=0.001, delay=1.0, label="pyramids->martinotti")
        r.connect(mt, pops[k], k=8, w=0.002 * g_inh * g_mt, delay=1.0, target="apical", label="martinotti->tufts")
    # background noise: a little independent drive to every cell
    # background: balanced, fluctuating excitation and inhibition (the
    # "high-conductance state"), so cells fire irregularly from fluctuations
    for k, p in pops.items():
        r.poisson(p, rate=noise_rate, w=noise_w, n_per_cell=2, label="noise E")
        r.poisson(p, rate=noise_rate, w=noise_w, n_per_cell=2, kind="I", label="noise I")
    r.poisson(bk, rate=noise_rate, w=noise_w * basket_noise, label="noise")
    return r


# ------------------------------------------------------------------ tests

def t_rest(build):
    r = build(tstop=3000)
    r.run(3000)
    parts, ok, tr = [], True, []
    for k, p in r.layers.items():
        good, s = r.health(p, 500, 3000, lo=0.3, hi=20)
        irregular = s["cv"] > 0.25
        ok &= good and irregular
        parts.append(f"{k} {s['mean']:.1f} Hz (CV {s['cv']:.2f})")
        t, ids = p.spikes(500, 3000)
        tr.append((f"raster:{k}", t, ids))
    gb, sb = r.health(r.pops["basket"], 500, 3000, lo=1, hi=60)
    ok &= gb
    parts.append(f"basket {sb['mean']:.0f} Hz")
    t, ids = r.pops["basket"].spikes(500, 3000)
    tr.append(("raster:basket", t, ids))
    return Result(ok, "; ".join(parts), tr)


def t_spread(build):
    t_on = 1500.0
    def thalamic_rate_fn(t):
        return 80.0 if t_on <= t < t_on + 25 else 5.0
    r = build(tstop=2500, thalamic_rate_fn=thalamic_rate_fn)
    r.run(2500)
    order = [k for k in ("l4", "l23", "l5") if k in r.layers]
    onset, peak = {}, {}
    tr = []
    for k in order + ["l6"]:
        p = r.layers[k]
        edges, rate = p.rate_trace(1300, 1800, 2.0)
        rate = np.convolve(rate, np.ones(3) / 3, mode="full")[:len(rate)]   # causal 6 ms smoothing: 2 ms bins are too noisy for onsets
        base, sd = rate[edges < t_on].mean(), rate[edges < t_on].std()
        win = (edges >= t_on) & (edges < t_on + 80)
        pk = rate[win].max()
        peak[k] = pk / max(base, 0.5)
        # onset: the half-maximum crossing of the response (robust to the
        # background rhythm, whose swings are large but never reach half the volley peak)
        half = base + 0.5 * (pk - base)
        idx = np.where(win & (rate >= half))[0]
        onset[k] = (edges[idx[0]] - t_on) if len(idx) and pk > 2 * base + 2.0 else np.nan
        tr.append((f"rate:{k} (thalamic volley at {t_on:.0f} ms)", edges, rate))
    lat = [onset[k] for k in order]
    # order at the 2 ms resolution of the bins (L4 and L2/3 can fall in the same bin)
    ok = all(np.isfinite(lat)) and all(b >= a - 2.0 for a, b in zip(lat, lat[1:])) and all(peak[k] > 2 for k in order)
    return Result(ok, "onset after the volley: " + ", ".join(f"{k} {fmt(onset[k], ' ms')} (x{peak[k]:.1f})" for k in order + ["l6"]), tr)


def t_area_specific(build, name):
    if name == "association_cortex":
        def th_fn(t):
            return 25.0 if 1200 <= t < 1600 or 2000 <= t < 2400 else 5.0
        def cx_fn(t):
            return 30.0 if 1600 <= t < 2000 or 2000 <= t < 2400 else 5.0
        r = build(tstop=2800, thalamic_rate_fn=th_fn, cortical_rate_fn=cx_fn)
        r.run(2800)
        p = r.layers["l23"]
        base = p.rates(600, 1200).mean()
        a, b, both = p.rates(1250, 1600).mean(), p.rates(1650, 2000).mean(), p.rates(2050, 2400).mean()
        ok = a > 1.1 * base and b > 1.1 * base and both > max(a, b)
        e, rt = p.rate_trace(500, 2800, 50)
        return Result(ok, f"L2/3 {base:.1f} Hz at rest; {a:.1f} Hz to input A, {b:.1f} Hz to input B, {both:.1f} Hz to both",
                      [("rate:L2/3 (A 1200-1600, B 1600-2000, both 2000-2400 ms)", e, rt)])
    if name == "motor_cortex":
        def cx_fn(t):
            return 30.0 if (t // 500) % 2 == 1 else 5.0
        r = build(tstop=3000, cortical_rate_fn=cx_fn)
        r.run(3000)
        p = r.layers["l5"]
        edges, rate = p.rate_trace(300, 3000, 50)
        target = np.array([cx_fn(t + 25) for t in edges])
        corr = np.corrcoef(rate, target)[0, 1]
        ok = corr > 0.6 and rate.max() < 60
        return Result(ok, f"L5 output correlation with the drive pattern {fmt(corr)} (peak {rate.max():.0f} Hz)",
                      [("rate:L5 rate (drive 5/30 Hz alternating every 500 ms)", edges, rate)])
    if name == "prefrontal_cortex":
        r = build(tstop=4000, nmda=True)
        r.run(4000)
        p = r.layers["l23"]
        early, late = p.rates(500, 2000).mean(), p.rates(2500, 4000).mean()
        g, s = r.health(p, 500, 4000, lo=0.3, hi=20)
        ok = g and abs(late - early) < 0.5 * max(early, 1) and s["cv"] > 0.3
        e, rt = p.rate_trace(300, 4000, 50)
        return Result(ok, f"L2/3 with slow recurrent synapses: {early:.1f} Hz early, {late:.1f} Hz late (CV {s['cv']:.2f})",
                      [("rate:L2/3 rate over 4 s", e, rt)])
    r = build(tstop=2000)
    r.run(2000)
    g, s = r.health(r.layers["l5"], 500, 2000, lo=0.3, hi=12)
    return Result(g, f"L5 {s['mean']:.1f} Hz", [])


TESTS = [
    Test("resting state", t_rest, "every layer 0.3-20 Hz with ISI CV > 0.25; baskets 1-60 Hz; no runaway"),
    Test("thalamic volley spreads through the layers", t_spread, "onset order L4 (if present) <= L2/3 <= L5; each > 2x baseline"),
]


def area_test(name):
    labels = {"association_cortex": "responds to either input, more to both",
              "motor_cortex": "layer 5 output follows drive",
              "prefrontal_cortex": "stable resting state with slow recurrence",
              "sensory_cortex": "layer 5 in range"}
    expect = {"association_cortex": "L2/3 > 1.1x to each input (inhibition-stabilised, so compressive); both > either alone",
              "motor_cortex": "correlation > 0.6, peak < 60 Hz",
              "prefrontal_cortex": "0.3-20 Hz, late within 50% of early, CV > 0.3",
              "sensory_cortex": "0.3-12 Hz"}
    return Test(labels[name], lambda build: t_area_specific(build, name), expect[name])
