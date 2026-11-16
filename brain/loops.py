"""
Loop tests (design doc, phase 3): modules joined by the connectome, each
loop with its own test, plus the health check on every region in every run.

    python brain/run_loop.py basal_ganglia-thalamus
    python brain/run_loop.py --all

Loops:
  olive-cerebellum-deep_nuclei  Purkinje simple/complex spikes; deep-nuclear rebound (inside the cerebellum module)
  thalamus-reticular            7-14 Hz spindles when drive is withdrawn (inside the thalamus module)
  basal_ganglia-thalamus        direct path releases the motor thalamus; indirect path holds it back
  cortex-thalamus               relay mode under awake drive; layer 4 follows the relay; layer 6 feedback does not degrade it
  motor-loops                   cortex-basal ganglia-thalamus-cortex and cortex-pons-cerebellum-thalamus-cortex, crossing the midline
  cortex-hippocampus-cortex     cortical input reaches the dentate, the dentate stays sparse, CA1 output returns to cortex
  corpus_callosum               the two hemispheres correlate without locking into one rhythm
"""
import numpy as np

from brain.assembly import Brain
from brain.regions import cerebellum, thalamus
from brain.testing import Test, Result, fmt


def _pulse(lo, hi, t_on, t_off):
    return lambda t: hi if t_on <= t < t_off else lo


def _mean_rate(pop, t0, t1):
    return float(pop.rates(t0, t1).mean())


def _raster(pop, t0, t1, label):
    t, ids = pop.spikes(t0, t1)
    return (f"raster:{label}", t, ids)


def _rate(pop, t0, t1, label, bin_ms=20.0):
    e, r = pop.rate_trace(t0, t1, bin_ms)
    return (f"rate:{label}", e, r)


def _health_result(b, t0, t1):
    ok, lines = b.health_lines(t0, t1)
    bad = [ln.split()[1] for ln in lines if ln.strip().startswith("OUT")]
    return Result(ok, "all populations in range" if ok else "out of range: " + ", ".join(bad), []), lines


# ------------------------------------------------------------ basal ganglia-thalamus

def t_bg_thalamus(make):
    out, traces, ok = [], [], True
    t_on, t_off = 900, 2400
    for kind, hz in (("D1", 25.0), ("D2", 40.0)):
        b = make(modules=["thalamus", "basal_ganglia"], sides=("L",), loops=["basal-ganglia"], tstop=3400,
                 build_opts={"basal_ganglia": {"drive": [(kind, 0, t_on, t_off, hz)]}})
        b.run(3400)
        th, bg = b.region("L", "thalamus"), b.region("L", "basal_ganglia")
        rel, gpi = th.pops["motor_relay"], bg.pops["gpi"]
        ch = bg.channels[0]["gpi"]
        # baseline: the windows before and after the drive (the relay drifts slowly)
        base = 0.5 * (_mean_rate(rel, 400, t_on) + _mean_rate(rel, t_off + 200, 3400))
        during = _mean_rate(rel, t_on + 100, t_off)
        g_base = 0.5 * (float(gpi.rates(400, t_on)[ch].mean()) + float(gpi.rates(t_off + 200, 3400)[ch].mean()))
        g_during = float(gpi.rates(t_on + 100, t_off)[ch].mean())
        ratio = during / max(base, 1e-3)
        this_ok = (ratio > 1.3) if kind == "D1" else (ratio < 0.85)
        ok &= this_ok and base > 0.5
        out.append(f"{kind} drive: GPi {g_base:.0f}->{g_during:.0f} Hz, motor relay {base:.1f}->{during:.1f} Hz (x{ratio:.2f})")
        traces += [_rate(rel, 300, 3400, f"motor relay rate ({kind} channel-0 drive {t_on}-{t_off} ms at {hz:.0f} Hz)", 50),
                   _raster(gpi, 300, 3400, f"GPi ({kind} drive)")]
    return Result(ok, "; ".join(out), traces)


# ------------------------------------------------------------ cortex-thalamus

def t_cortex_thalamus(make):
    """Relay mode with layer 6 feedback: the relay and layer 4 follow an alternating 8/40 Hz input.
    L4 is scored over the columns that receive thalamic input (the connectome's t0/t1 -> sensory cortex
    pathways). Test-definition change approved in review, 15 Nov 2026: column t2 has had no relay input since
    the go-cue patch was unwired from sensory cortex (README item 19), so its correlation with the input
    measures nothing; the threshold (> 0.5) is unchanged. Before, all of L4 was scored (0.62 with t2 wired)."""
    from brain import connectome
    fed = sorted(int(p.post[1:]) for p in connectome.PATHWAYS
                 if p.dst_region == "sensory_cortex" and p.dst_port == "thalamus" and p.post and p.post[0] == "t")
    fn = lambda t: 40.0 if (t // 500) % 2 == 1 else 8.0
    res = {}
    traces = []
    for label, loops in (("with loop", ["cortex-thalamus"]), ("no loop", [])):
        b = make(modules=["thalamus", "sensory_cortex"], sides=("L",), loops=loops, tstop=3000, sensory_rate_fn=fn)
        b.run(3000)
        th, cx = b.region("L", "thalamus"), b.region("L", "sensory_cortex")
        rel, l4 = th.pops["sensory_relay"], cx.pops["l4"]
        e, r_rel = rel.rate_trace(300, 3000, 50)
        cols = np.array_split(np.arange(l4.n), 3)
        fed_idx = np.concatenate([cols[c] for c in fed])
        ts, ids = l4.spikes(300, 3000)
        cnt, _ = np.histogram(ts[np.isin(ids, fed_idx)], np.arange(300, 3000 + 50, 50))
        r_l4 = (cnt / len(fed_idx) / 0.05)[:len(e)]        # L4 rate in the thalamus-fed columns
        target = np.array([fn(t + 25) for t in e])
        corr_rel = np.corrcoef(r_rel, target)[0, 1]
        corr_l4 = np.corrcoef(r_l4, target)[0, 1]
        hi = r_rel[target > 20].mean()
        lo = r_rel[target < 20].mean()
        bf = thalamus._burst_fraction(rel, 300, 3000)
        res[label] = dict(corr_rel=corr_rel, corr_l4=corr_l4, contrast=hi / max(lo, 0.1), bf=bf, rel=r_rel.mean(), l4=r_l4.mean())
        if label == "with loop":
            traces += [_rate(rel, 300, 3000, "sensory relay (input 8/40 Hz alternating every 500 ms)", 50),
                       _rate(l4, 300, 3000, "sensory cortex layer 4", 50), _raster(cx.pops["l6"], 300, 3000, "layer 6")]
    w, n = res["with loop"], res["no loop"]
    ok = w["corr_rel"] > 0.7 and w["corr_l4"] > 0.5 and w["bf"] < 0.3 and w["contrast"] >= 0.9 * n["contrast"]
    return Result(ok, f"relay {w['rel']:.1f} Hz, corr with input {fmt(w['corr_rel'])} (burst fraction {fmt(w['bf'])}); "
                      f"L4 (columns {', '.join(f't{c}' for c in fed)}) {w['l4']:.1f} Hz, corr {fmt(w['corr_l4'])}; relay contrast high/low {w['contrast']:.2f} with the loop vs {n['contrast']:.2f} with generated L6",
                  traces)


# ------------------------------------------------------------ motor loops

def t_motor_loops(make):
    t_on, t_off = 1500, 1900
    b = make(modules=["motor_cortex", "basal_ganglia", "thalamus", "brainstem", "cerebellum"], sides=("L", "R"),
             loops=["cortex-thalamus", "basal-ganglia", "cerebellum"], tstop=4000,
             stand_in_rate_fns={("L", "motor_cortex", "feedforward"): _pulse(5.0, 60.0, t_on, t_off),
                                ("L", "motor_cortex", "feedback"): _pulse(5.0, 60.0, t_on, t_off)})
    b.run(4000)
    b.health_window = (2500, 4000)
    L5 = b.region("L", "motor_cortex").pops["l5"]
    pon = b.region("M", "brainstem").pops["pontine"]
    half_L = b._half(pon, "L")
    gr_R, pk_R, dn_R = (b.region("R", "cerebellum").pops[k] for k in ("granule", "purkinje", "deep_nuclear"))
    gr_L = b.region("L", "cerebellum").pops["granule"]
    rel_L = b.region("L", "thalamus").pops["motor_relay"]
    gpi_L = b.region("L", "basal_ganglia").pops["gpi"]

    def resp(pop, idx=None, w0=(1000, t_on), w1=(t_on + 20, t_off)):
        r0, r1 = pop.rates(*w0), pop.rates(*w1)
        if idx is not None:
            r0, r1 = r0[idx], r1[idx]
        return float(r0.mean()), float(r1.mean())
    l5 = resp(L5)
    po = resp(pon, half_L)
    po_other = resp(pon, b._half(pon, "R"))
    gr = resp(gr_R)
    grl = resp(gr_L)
    pk = resp(pk_R)
    dn = resp(dn_R)
    rl = resp(rel_L)
    gp = resp(gpi_L, b.region("L", "basal_ganglia").channels[0]["gpi"])
    x = lambda a: a[1] / max(a[0], 1e-3)
    crossed = x(gr) > 1.1 and x(gr) > x(grl) + 0.08 and x(po) > 1.2 and x(po) > x(po_other) + 0.1
    engaged = abs(x(rl) - 1) > 0.1 or abs(x(gp) - 1) > 0.1
    settled, _ = b.health_lines(2500, 4000)
    ok = x(l5) > 1.2 and crossed and engaged and settled
    detail = (f"L motor L5 {l5[0]:.1f}->{l5[1]:.1f} Hz; pontine (L half) {po[0]:.1f}->{po[1]:.1f} Hz vs R half x{x(po_other):.2f}; "
              f"R granule x{x(gr):.2f} vs L granule x{x(grl):.2f}; R Purkinje x{x(pk):.2f}, R deep nuclear x{x(dn):.2f}; "
              f"L motor relay {rl[0]:.1f}->{rl[1]:.1f} Hz; L GPi ch0 {gp[0]:.0f}->{gp[1]:.0f} Hz; settled after: {'yes' if settled else 'no'}")
    traces = [_rate(L5, 500, 4000, "L motor cortex L5 (cortical inputs 60 Hz 1500-1900 ms)"), _rate(pon, 500, 4000, "pontine"),
              _rate(gr_R, 500, 4000, "R granule cells"), _raster(pk_R, 500, 4000, "R Purkinje"),
              _rate(dn_R, 500, 4000, "R deep nuclear"), _rate(rel_L, 500, 4000, "L motor relay"), _raster(gpi_L, 500, 4000, "L GPi")]
    return Result(ok, detail, traces)


# ------------------------------------------------------------ cortex-hippocampus-cortex

def t_cortex_hippocampus(make):
    """Two assemblies: (1) association cortex + hippocampus, cortical input
    pulsed: the dentate responds and stays sparse; (2) hippocampus +
    prefrontal cortex, entorhinal stand-in pulsed: CA1 rises and prefrontal
    L2/3 follows through the CA1 return."""
    t_on, t_off, tstop = 1500, 3000, 4000
    rr = lambda p: (0.5 * (float(p.rates(500, t_on).mean()) + float(p.rates(t_off + 200, tstop).mean())),
                    float(p.rates(t_on + 20, t_off).mean()))
    x = lambda a: a[1] / max(a[0], 1e-3)
    # (1) cortex -> dentate
    b = make(modules=["association_cortex", "hippocampus"], sides=("L",), loops=["hippocampus"], tstop=tstop,
             stand_in_rate_fns={("association_cortex", "feedforward"): _pulse(5.0, 80.0, t_on, t_off),
                                ("association_cortex", "thalamus"): _pulse(5.0, 80.0, t_on, t_off)})
    b.run(tstop)
    b.health_window = (500, t_on)
    hp, ac = b.region("L", "hippocampus"), b.region("L", "association_cortex")
    dg, c3 = hp.pops["dentate"], hp.pops["ca3"]
    dg_r, c3_r, ac_r = rr(dg), rr(c3), rr(ac.pops["l23"])
    dg_active = float(np.mean(dg.rates(500, t_on) > 0))
    traces = [_rate(ac.pops["l23"], 500, tstop, "association L2/3 (both inputs 80 Hz 1500-3000 ms)", 50), _raster(dg, 500, tstop, "dentate")]
    # (2) CA1 -> prefrontal cortex
    b = make(modules=["hippocampus", "prefrontal_cortex"], sides=("L",), loops=["hippocampus"], tstop=tstop,
             stand_in_rate_fns={("hippocampus", "entorhinal"): _pulse(10.0, 40.0, t_on, t_off)})
    b.run(tstop)
    b.health_window = (500, t_on)
    hp, pf = b.region("L", "hippocampus"), b.region("L", "prefrontal_cortex")
    c1_r, pf_r = rr(hp.pops["ca1"]), rr(pf.pops["l23"])
    traces += [_rate(hp.pops["ca1"], 500, tstop, "CA1 (entorhinal input 40 Hz 1500-3000 ms)", 50), _rate(pf.pops["l23"], 500, tstop, "prefrontal L2/3", 50)]
    sparse = dg_r[0] < 3.0 and dg_active < 0.5
    reaches = x(dg_r) > 1.3
    returns = x(c1_r) > 1.1 and x(pf_r) > 1.05
    ok = sparse and reaches and returns
    detail = (f"dentate {dg_r[0]:.2f} Hz at rest ({100 * dg_active:.0f}% active), x{x(dg_r):.2f} to cortical input (association L2/3 x{x(ac_r):.2f}, CA3 x{x(c3_r):.2f}); "
              f"CA1 {c1_r[0]:.1f}->{c1_r[1]:.1f} Hz to entorhinal input, prefrontal L2/3 {pf_r[0]:.1f}->{pf_r[1]:.1f} Hz through the CA1 return")
    return Result(ok, detail, traces)


# ------------------------------------------------------------ corpus callosum

def t_callosum(make):
    res, traces = {}, []
    for label, loops in (("with", ["callosum"]), ("without", [])):
        b = make(modules=["sensory_cortex"], sides=("L", "R"), loops=loops, tstop=3000)
        b.run(3000)
        L = b.region("L", "sensory_cortex").pops["l23"]
        R = b.region("R", "sensory_cortex").pops["l23"]
        # slow co-modulation: correlation of the 100 ms rate envelopes
        e, rl = L.rate_trace(500, 3000, 100)
        _, rr = R.rate_trace(500, 3000, 100)
        corr = np.corrcoef(rl, rr)[0, 1]
        # locking: peak of the cross-correlation of the 5 ms rates within +-30 ms
        _, fl = L.rate_trace(500, 3000, 5)
        _, fr = R.rate_trace(500, 3000, 5)
        fl, fr = (fl - fl.mean()) / fl.std(), (fr - fr.mean()) / fr.std()
        lags = range(-6, 7)
        xc = [np.mean(fl[max(0, -k):len(fl) - max(0, k)] * fr[max(0, k):len(fr) - max(0, -k)]) for k in lags]
        lock = float(np.max(np.abs(xc)))
        hc, _ = b.health_lines(500, 3000)
        res[label] = dict(corr=corr, lock=lock, L=rl.mean(), R=rr.mean(), ok=hc)
        if label == "with":
            traces += [_rate(L, 500, 3000, "L sensory L2/3"), _rate(R, 500, 3000, "R sensory L2/3")]
    w, n = res["with"], res["without"]
    # coupled: the fast cross-correlation rises with the callosum; not locked: it stays well below 1
    ok = w["lock"] > n["lock"] + 0.05 and w["lock"] < 0.6 and w["ok"]
    return Result(ok, f"L/R L2/3 peak cross-correlation (5 ms, +-30 ms lag) {w['lock']:.2f} with the callosum vs {n['lock']:.2f} without; "
                      f"slow envelope correlation (100 ms) {fmt(w['corr'])} vs {fmt(n['corr'])}; L {w['L']:.1f} Hz, R {w['R']:.1f} Hz",
                  traces)


CALLOSUM_SEEDS = (1, 2, 3)
CALLOSUM_MS = 10000.0


def t_callosum_powered(make):
    """The powered corpus-callosum test (PLAN S-E, 15 Nov 2026), replacing the single 3 s run, whose
    "without" value moved 0.08 -> 0.12 -> 0.19 between runs with nothing changed. For each of 3 seeds, the
    two sensory cortices run 10 s with and without the callosum; the measure is the mean cross-correlation
    of the L and R L2/3 rates (5 ms bins) over lags within +-10 ms. Pass: with > without by >= 3 standard
    errors of the paired (same-seed) difference, the mean "with" value < 0.6 (coupled, not locked), and
    every population in range."""
    t0, t1 = 500.0, CALLOSUM_MS
    m = {"with": [], "without": []}
    healthy, traces = True, []
    for seed in CALLOSUM_SEEDS:
        for label, loops in (("with", ["callosum"]), ("without", [])):
            b = make(modules=["sensory_cortex"], sides=("L", "R"), loops=loops, tstop=t1, seed=seed)
            b.run(t1)
            L = b.region("L", "sensory_cortex").pops["l23"]
            R = b.region("R", "sensory_cortex").pops["l23"]
            _, fl = L.rate_trace(t0, t1, 5)
            _, fr = R.rate_trace(t0, t1, 5)
            fl, fr = (fl - fl.mean()) / fl.std(), (fr - fr.mean()) / fr.std()
            xc = [np.mean(fl[max(0, -k):len(fl) - max(0, k)] * fr[max(0, k):len(fr) - max(0, -k)]) for k in range(-2, 3)]
            m[label].append(float(np.mean(xc)))
            hc, _ = b.health_lines(t0, t1)
            healthy &= hc
            if label == "with" and seed == CALLOSUM_SEEDS[0]:
                traces += [_rate(L, t0, 3000, "L sensory L2/3 (seed 1)"), _rate(R, t0, 3000, "R sensory L2/3 (seed 1)")]
    w, n = np.array(m["with"]), np.array(m["without"])
    d = w - n
    se = float(d.std(ddof=1) / np.sqrt(len(d)))
    ok = d.mean() >= 3 * se and d.mean() > 0 and w.mean() < 0.6 and healthy
    return Result(ok, f"mean L/R L2/3 cross-correlation (5 ms bins, lags within +-10 ms), seeds {CALLOSUM_SEEDS}: with "
                      f"{', '.join(f'{x:.3f}' for x in w)} (mean {w.mean():.3f}), without {', '.join(f'{x:.3f}' for x in n)} "
                      f"(mean {n.mean():.3f}); difference {d.mean():+.3f}, SE {se:.3f} ({d.mean() / max(se, 1e-9):.1f} SE)"
                      + ("" if healthy else "; a population out of range"), traces)

# For each loop: (region module whose own tests cover it, or None) and the tests.
# The runner adds a health check of every region in the last assembly a test built.
LOOPS = {
    "olive-cerebellum-deep_nuclei": ("cerebellum", [cerebellum.TESTS[0], cerebellum.TESTS[2]]),
    "thalamus-reticular": ("thalamus", [thalamus.TESTS[1]]),
    "basal_ganglia-thalamus": (None, [Test("direct path releases, indirect path holds the motor thalamus", t_bg_thalamus,
                                           "motor relay > 1.3x with D1 drive, < 0.85x with D2 drive (channel 0)")]),
    "cortex-thalamus": (None, [Test("relay mode with layer 6 feedback", t_cortex_thalamus,
                                    "relay follows input (corr > 0.7, burst fraction < 0.3); L4 corr > 0.5; relay contrast not degraded by the loop")]),
    "motor-loops": (None, [Test("motor command crosses to the cerebellum and returns", t_motor_loops,
                                "L5 > 1.2x; L pontine half > 1.2x and more than the R half; R granule > 1.1x and more than L; motor relay or GPi engaged; all in range afterwards")]),
    "cortex-hippocampus-cortex": (None, [Test("cortex -> dentate (sparse) -> CA1 -> cortex", t_cortex_hippocampus,
                                              "dentate < 3 Hz and < 50% active, > 1.3x to cortical input; CA1 > 1.1x to entorhinal input and prefrontal L2/3 > 1.05x through the CA1 return")]),
    "corpus_callosum": (None, [Test("hemispheres correlate without locking (powered)", t_callosum_powered,
                                    "3 seeds x 10 s: mean cross-correlation within +-10 ms higher with the callosum by >= 3 SE, "
                                    "< 0.6 (coupled, not locked); all layers in range")]),
}
