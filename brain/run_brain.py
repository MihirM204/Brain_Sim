"""
Run the whole brain (phase 4): every module on both sides, the brainstem in
the middle, joined by the connectome.

    python brain/run_brain.py                  # the stability run (10 s) and the signatures
    python brain/run_brain.py --test all       # plus the neuromodulator manipulations
    python brain/run_brain.py --test parkinson --tstop 4000 --threads 10
    python brain/run_brain.py --tstop 2000     # a short run to see that it goes

Tests (design doc, phase 4):
  stability    runs for --tstop ms (default 10 s) with every population inside its physiological range
  signatures   at the same time: pallidal pacemaking, Purkinje simple spikes, sparse dentate, low-rate cortex
  acetylcholine  more acetylcholine -> stronger hippocampal theta and a more responsive cortex
  sleep        less noradrenaline and acetylcholine -> slower, more synchronous cortex/thalamus and spindles
  parkinson    no dopamine -> higher basal-ganglia output and a suppressed motor thalamus

Writes brain/results/brain_<test>.png / .txt and brain/results/brain_rates.txt.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))

import progress  # noqa: E402,F401
import numpy as np  # noqa: E402
from neuron import h  # noqa: E402

if not hasattr(h, "hh2"):
    raise SystemExit("Mechanisms not compiled: run `nrnivmodl mod` inside the brain folder first.")

from brain.assembly import Brain  # noqa: E402
from brain.regions import cerebellum  # noqa: E402
from brain.regions.hippocampus import _theta  # noqa: E402
from brain.report import report  # noqa: E402
from brain.testing import Test, Result, fmt  # noqa: E402


def _rate(pop, t0, t1, label, bin_ms=20.0):
    e, r = pop.rate_trace(t0, t1, bin_ms)
    return (f"rate:{label}", e, r)


def _raster(pop, t0, t1, label):
    t, ids = pop.spikes(t0, t1)
    return (f"raster:{label}", t, ids)


def _level(mod, label):
    t, _, lv = mod.levels()
    return (f"level:{label}", t, lv)


def _complex_spikes(pk, io, t0, t1):
    """Complex-spike rate (Hz per Purkinje cell): olive spikes, each followed by
    >= 2 Purkinje spikelets within 3-18 ms (the cerebellum module's measure)."""
    rate, spikelets, _ = cerebellum._complex_spikes(pk, io, t0, t1)
    return rate if (spikelets is not np.nan and spikelets >= 2) else 0.0


# ------------------------------------------------------------------ tests

def t_stability(make, tstop):
    b = make(tstop=tstop)
    b.run(tstop)
    ok, lines = b.health_lines(500, tstop)
    # drift: compare the first and last thirds for every population
    drift = []
    for (side, m), r in b.regions.items():
        for name, p in r.pops.items():
            a = p.rates(500, 500 + (tstop - 500) / 3).mean()
            c = p.rates(tstop - (tstop - 500) / 3, tstop).mean()
            if a > 0.5 and (c > 2.5 * a or c < 0.4 * a):
                drift.append(f"{r.name}.{name} {a:.1f}->{c:.1f} Hz")
    ok = ok and not drift
    bad = [ln.split()[1] for ln in lines if ln.strip().startswith("OUT")]
    detail = (f"{b.n_cells()} cells, {b.n_compartments()} compartments ran {tstop / 1000:.0f} s in {b.wall / 60:.0f} min; "
              + ("every population in range" if not bad else "out of range: " + ", ".join(bad))
              + ("" if not drift else "; drifting: " + ", ".join(drift)))
    traces = []
    for side in b.sides:
        for m, pop in (("sensory_cortex", "l23"), ("motor_cortex", "l5"), ("thalamus", "sensory_relay"),
                       ("basal_ganglia", "gpi"), ("hippocampus", "ca1"), ("cerebellum", "purkinje")):
            if side == "R" and m != "sensory_cortex":
                continue
            traces.append(_raster(b.region(side, m).pops[pop], 500, min(tstop, 4500), f"{side} {m} {pop}"))
    for name, mod in b.modulators.items():
        traces.append(_level(mod, name))
    return Result(ok, detail, traces), b, lines


def t_signatures(b, t0, t1):
    out, ok = [], True
    for side in b.sides:
        gp = b.region(side, "basal_ganglia").pops["gpi"]
        pk = b.region(side, "cerebellum").pops["purkinje"]
        io = b.region(side, "cerebellum").pops["olive"]
        dg = b.region(side, "hippocampus").pops["dentate"]
        cx = [b.region(side, a).pops["l23"] for a in ("sensory_cortex", "association_cortex", "prefrontal_cortex", "motor_cortex")]
        g_rate, g_cv = gp.rates(t0, t1).mean(), np.median(gp.cvs(t0, t1))
        p_rate, cs = pk.rates(t0, t1).mean(), _complex_spikes(pk, io, t0, t1)
        d_rate, d_active = dg.rates(t0, t1).mean(), np.mean(dg.rates(t0, t1) > 0)
        c_rates = [p.rates(t0, t1).mean() for p in cx]
        c_cv = np.median(np.concatenate([p.cvs(t0, t1) for p in cx]))
        this = (20 <= g_rate <= 100 and g_cv < 0.8 and 20 <= p_rate <= 120 and 0.2 <= cs <= 4
                and d_rate < 3 and d_active < 0.5 and all(0.3 <= c <= 20 for c in c_rates) and c_cv > 0.25)
        ok &= this
        out.append(f"{side}: GPi {g_rate:.0f} Hz (CV {g_cv:.2f}); Purkinje {p_rate:.0f} Hz simple, {cs:.1f} Hz complex; "
                   f"dentate {d_rate:.2f} Hz ({100 * d_active:.0f}% active); cortex L2/3 {'/'.join(f'{c:.1f}' for c in c_rates)} Hz (CV {c_cv:.2f})")
    return Result(ok, "; ".join(out), [])


def _theta_ratio(b, side, t0, t1):
    hp = b.region(side, "hippocampus")
    return _theta(hp.pops["ca1"], t0, t1)


_last_values = {}      # the numbers of the last acetylcholine / sleep run (for the powered tests)

POWERED_SEEDS = (1, 2, 3)   # review 19 Nov 2026, 12:30: scatter SD of the log ratio 0.25 per 2 s half; 3 seeds x 5 s halves
POWERED_MS = float(os.environ.get("BRAIN_POWERED_MS", 10000.0))   # (env: short smoke runs only)
                            # give a standard error <= 10% (seeds x half / 2 s = 7.5 >= 6.9)


def powered(name, make_seeded, out_dir, seeds=None):
    """The re-powered acetylcholine / sleep test (review 19 Nov 2026, 12:30): brain seeds 1-3, 10 s runs with the
    stimulus from 5 s, the unchanged analysis on each half; verdict from the means over seeds, thresholds unchanged.
    The single-seed tests stay as quick checks, no longer verdicts."""
    smoke = bool(os.environ.get("BRAIN_POWERED_MS"))
    store = os.path.join(out_dir, f"brain_{name}_powered_seeds.json")
    import json as _json
    kept = {} if smoke or not os.path.exists(store) else {int(k): v for k, v in _json.load(open(store)).items()}
    rows = []
    for sd in (seeds or POWERED_SEEDS):
        fn = t_acetylcholine if name == "acetylcholine" else t_sleep
        fn(lambda **kw: make_seeded(sd, **kw), tstop=POWERED_MS)
        rows.append(dict(seed=sd, **_last_values))
        print(f"  seed {sd}: " + ", ".join(f"{k} {v:.3f}" for k, v in _last_values.items()), flush=True)
    if not smoke:            # per-seed values kept, so that seeds added later (review 18:10: 4 and 5) join the verdict
        if os.path.exists(store):    # re-read just before writing: seeds run side by side each add their own
            kept.update({int(k): v for k, v in _json.load(open(store)).items()})
        for r in rows:
            kept[r["seed"]] = {k: v for k, v in r.items() if k != "seed"}
        _json.dump({str(k): v for k, v in sorted(kept.items())}, open(store, "w"), indent=1)
        rows = [dict(seed=k, **v) for k, v in sorted(kept.items())]
    mean = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k != "seed"}
    if name == "acetylcholine":
        lr = [np.log(r["theta_b"] / r["theta_a"]) for r in rows]
        ok = all(r["level"] > 1.3 for r in rows) and mean["theta_b"] / mean["theta_a"] >= 1.3 and mean["cx_b"] >= mean["cx_a"]
        verdict = (f"levels {', '.join(f'{r['level']:.2f}' for r in rows)}; mean CA1 theta ratio {mean['theta_a']:.2f} -> "
                   f"{mean['theta_b']:.2f} (x{mean['theta_b'] / mean['theta_a']:.2f}, needs >= 1.3); mean cortex L2/3 "
                   f"{mean['cx_a']:.2f} -> {mean['cx_b']:.2f} Hz")
    else:
        lr = [np.log(r["sp_b"] / r["sp_a"]) for r in rows]
        ok = (all(r["level"] < 0.5 for r in rows) and (mean["sp_b"] >= 1.5 * mean["sp_a"] or mean["sync_b"] >= 1.2 * mean["sync_a"])
              and mean["bf_b"] > mean["bf_a"])
        flag = [r["seed"] for r in rows if r["level"] > 0.06]
        verdict = (f"levels {', '.join(f'{r['level']:.2f}' for r in rows)}{' (above 0.06 on seed ' + str(flag) + ')' if flag else ''}; "
                   f"mean relay spindle-band power {mean['sp_a']:.2f} -> {mean['sp_b']:.2f} (x{mean['sp_b'] / mean['sp_a']:.2f}, "
                   f"needs >= 1.5) or synchrony {mean['sync_a']:.2f} -> {mean['sync_b']:.2f} (x{mean['sync_b'] / mean['sync_a']:.2f}, "
                   f"needs >= 1.2); mean relay bursts {mean['bf_a']:.2f} -> {mean['bf_b']:.2f}")
    se = float(np.std(lr, ddof=1) / np.sqrt(len(lr)))
    text = (f"{name} (powered: seeds {tuple(r['seed'] for r in rows)}, {POWERED_MS / 1000:.0f} s, stimulus from {POWERED_MS / 2000:.0f} s): "
            f"{'PASS' if ok else 'FAIL'}\n  {verdict}\n  standard error of the log ratio across seeds {se:.3f}\n"
            + "\n".join("  seed {}: ".format(r["seed"]) + ", ".join(f"{k} {v:.3f}" for k, v in r.items() if k != "seed") for r in rows))
    print(text, flush=True)
    dest = (os.path.join(out_dir, "diag", f"powered_smoke_{name}.txt") if smoke   # smoke never writes the verdict file
            else os.path.join(out_dir, f"brain_{name}_powered.txt"))
    open(dest, "w").write(text + "\n")
    return ok


def t_acetylcholine(make, tstop=4000):
    """Raise the acetylcholine group's firing by current injection for the second half."""
    b = make(tstop=tstop)
    bs = b.region("M", "brainstem")
    ach = bs.pops["acetylcholine"]
    clamps = []
    for c in ach.cells:
        ic = h.IClamp(c.soma(0.5))
        ic.delay, ic.dur, ic.amp = tstop / 2, 1e9, 0.12   # 0.08 until 18 Nov 2026: stimulus re-calibrated after the
        # modulator cell gained napi + km (10 Nov); brainstem alone, level in the second half: 0.08 -> 1.21-1.28,
        # 0.10 -> 1.30-1.32, 0.12 -> 1.35-1.41 (dt 0.05 / 0.025); 1.35 = the verified test's level. Criteria unchanged
        c.attach(ic)
        clamps.append(ic)
    b.run(tstop)
    t0a, t1a, t0b, t1b = 500, tstop / 2, tstop / 2 + 500, tstop
    th_a = np.mean([_theta_ratio(b, s, t0a, t1a)[1] for s in b.sides])
    th_b = np.mean([_theta_ratio(b, s, t0b, t1b)[1] for s in b.sides])
    lvl = bs.mods["acetylcholine"].level
    cx = [b.region(s, a).pops["l23"] for s in b.sides for a in ("sensory_cortex", "association_cortex")]
    cx_a = np.mean([p.rates(t0a, t1a).mean() for p in cx])
    cx_b = np.mean([p.rates(t0b, t1b).mean() for p in cx])
    ok = lvl > 1.3 and th_b > th_a * 1.3 and cx_b >= cx_a
    _last_values.clear(); _last_values.update(level=lvl, theta_a=th_a, theta_b=th_b, cx_a=cx_a, cx_b=cx_b)
    ca1 = b.region("L", "hippocampus").pops["ca1"]
    return Result(ok, f"acetylcholine level {lvl:.2f} in the second half; CA1 theta ratio {th_a:.1f} -> {th_b:.1f}; cortex L2/3 {cx_a:.1f} -> {cx_b:.1f} Hz",
                  [_level(bs.mods["acetylcholine"], "acetylcholine"), _rate(ca1, 500, tstop, "L CA1", 10), _raster(ca1, 500, tstop, "L CA1")])


def _sync(pop, t0, t1, bin_ms=10.0):
    e, r = pop.rate_trace(t0, t1, bin_ms)
    return r.std() / max(r.mean(), 1e-3)


def _sync_count(pop, t0, t1, bin_ms=10.0):
    """The CV _sync would have for independent Poisson cells at the same rate (1 / sqrt(n * rate * bin)): reporting only
    (review 20 Nov 2026, 07:50), so the raw CV can be read against what counting alone gives; the criterion is unchanged."""
    rate = float(np.mean(pop.rates(t0, t1)))
    return 1.0 / np.sqrt(max(pop.n * rate * bin_ms / 1000.0, 1e-9))


def _spindle_power(pop, t0, t1):
    e, r = pop.rate_trace(t0, t1, 5.0)
    r = r - r.mean()
    ps = np.abs(np.fft.rfft(r)) ** 2
    f = np.fft.rfftfreq(len(r), 0.005)
    band = (f >= 7) & (f <= 14)
    ref = (f >= 2) & (f <= 60)
    return ps[band].mean() / max(ps[ref].mean(), 1e-9)


def t_sleep(make, tstop=4000):
    """Silence noradrenaline and acetylcholine for the second half (hyperpolarising current)."""
    b = make(tstop=tstop)
    bs = b.region("M", "brainstem")
    for name in ("noradrenaline", "acetylcholine"):
        for c in bs.pops[name].cells:
            ic = h.IClamp(c.soma(0.5))
            ic.delay, ic.dur, ic.amp = tstop / 2, 1e9, -0.20   # -0.15 until 18 Nov 2026: re-calibrated as for acetylcholine;
            # brainstem alone, mean NA + ACh level: -0.15 -> 0.06 (ACh 0.11), -0.20 -> 0.02; in the whole brain -0.15 left
            # 0.19 (synaptic input lifts the cells); 0.05 = the verified test's level. Criteria unchanged
            c.attach(ic)
    b.run(tstop)
    t0a, t1a, t0b, t1b = 500, tstop / 2, tstop / 2 + 500, tstop
    lv = np.mean([bs.mods[n].level for n in ("noradrenaline", "acetylcholine")])
    rel = [b.region(s, "thalamus").pops["sensory_relay"] for s in b.sides]
    cx = [b.region(s, "sensory_cortex").pops["l23"] for s in b.sides]
    sync_a = np.mean([_sync(p, t0a, t1a) for p in cx])
    sync_b = np.mean([_sync(p, t0b, t1b) for p in cx])
    cnt_a = np.mean([_sync_count(p, t0a, t1a) for p in cx])
    cnt_b = np.mean([_sync_count(p, t0b, t1b) for p in cx])
    sp_a = np.mean([_spindle_power(p, t0a, t1a) for p in rel])
    sp_b = np.mean([_spindle_power(p, t0b, t1b) for p in rel])
    bf_a = np.mean([_burst_fraction(p, t0a, t1a) for p in rel])
    bf_b = np.mean([_burst_fraction(p, t0b, t1b) for p in rel])
    ok = lv < 0.5 and (sync_b > sync_a * 1.2 or sp_b > sp_a * 1.5) and bf_b > bf_a
    _last_values.clear(); _last_values.update(level=lv, sync_a=sync_a, sync_b=sync_b, sp_a=sp_a, sp_b=sp_b, bf_a=bf_a, bf_b=bf_b)
    return Result(ok, f"noradrenaline+acetylcholine level {lv:.2f} in the second half; cortex synchrony {sync_a:.2f} -> {sync_b:.2f} "
                      f"(/ counting: {sync_a / cnt_a:.1f} -> {sync_b / cnt_b:.1f}); "
                      f"relay spindle-band power {sp_a:.2f} -> {sp_b:.2f}, relay burst fraction {bf_a:.2f} -> {bf_b:.2f}",
                  [_level(bs.mods["noradrenaline"], "noradrenaline"), _rate(cx[0], 500, tstop, "L sensory L2/3", 10),
                   _raster(rel[0], 500, tstop, "L sensory relay")])


def t_parkinson(make, tstop=5000):
    """Silence the dopamine cells from 1500 ms; the level (smoothed over 500 ms)
    is gone by about 3000 ms, so the second window is 3000 ms to the end."""
    b = make(tstop=tstop)
    bs = b.region("M", "brainstem")
    for c in bs.pops["dopamine"].cells:
        ic = h.IClamp(c.soma(0.5))
        ic.delay, ic.dur, ic.amp = 1500, 1e9, -0.3
        c.attach(ic)
    b.run(tstop)
    t0a, t1a, t0b, t1b = 500, 1500, 3000, tstop
    lv = bs.mods["dopamine"].level
    gpi = [b.region(s, "basal_ganglia").pops["gpi"] for s in b.sides]
    d2 = [b.region(s, "basal_ganglia").pops["msn_d2"] for s in b.sides]
    rel = [b.region(s, "thalamus").pops["motor_relay"] for s in b.sides]
    m = lambda pops, t0, t1: float(np.mean([p.rates(t0, t1).mean() for p in pops]))
    g_a, g_b = m(gpi, t0a, t1a), m(gpi, t0b, t1b)
    r_a, r_b = m(rel, t0a, t1a), m(rel, t0b, t1b)
    d_a, d_b = m(d2, t0a, t1a), m(d2, t0b, t1b)
    ok = lv < 0.3 and g_b > 1.08 * g_a and r_b < 0.9 * r_a
    return Result(ok, f"dopamine level {lv:.2f} at the end; D2 MSNs {d_a:.1f} -> {d_b:.1f} Hz; GPi {g_a:.0f} -> {g_b:.0f} Hz; motor relay {r_a:.1f} -> {r_b:.1f} Hz",
                  [_level(bs.mods["dopamine"], "dopamine"), _raster(gpi[0], 500, tstop, "L GPi"), _rate(rel[0], 500, tstop, "L motor relay", 50)])


from brain.regions.thalamus import _burst_fraction  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", default="stability", help="stability | acetylcholine | sleep | parkinson | all")
    ap.add_argument("--tstop", type=float, default=10000.0, help="ms for the stability run (default 10 s)")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--no-figure", action="store_true")
    # N6a (review 19 Nov 2026, 03:05): put ONE setting back at HEAD, as a run option (model defaults untouched)
    ap.add_argument("--powered", action="store_true", help="acetylcholine / sleep: the re-powered test (seeds 1-3, 10 s, "
                    "verdict from the means; review 19 Nov 2026, 12:30)")
    ap.add_argument("--powered-seeds", default=None, help="with --powered: run these brain seeds (comma list) and add them to the "
                    "stored ones; the verdict is over every stored seed")
    ap.add_argument("--seed", type=int, default=None, help="the brain's build seed (default config.json's); N7 seed scatter")
    ap.add_argument("--parallel-loops", choices=["on", "off"], default=None, help="basal_ganglia.PARALLEL_LOOPS")
    ap.add_argument("--lat-w", type=float, default=None, help="basal_ganglia.LAT_W (D1 -> D1 between channels)")
    ap.add_argument("--ts-scale", type=float, default=None, help="basal_ganglia.TS_SCALE (thalamostriatal / go-cue)")
    ap.add_argument("--ctx-striatum-scale", type=float, default=None, help="scale of the cortex -> striatum pathways")
    ap.add_argument("--no-shared-fanin", action="store_true", help="striatal cortex ports not shared: each pathway its own k")
    a = ap.parse_args()
    from brain.regions import basal_ganglia as _bgm
    from brain import connectome as _cn
    put_back = []
    if a.parallel_loops:
        _bgm.PARALLEL_LOOPS = a.parallel_loops == "on"; put_back.append(f"PARALLEL_LOOPS {_bgm.PARALLEL_LOOPS}")
    if a.lat_w is not None:
        _bgm.LAT_W = a.lat_w; put_back.append(f"LAT_W {a.lat_w}")
    if a.ts_scale is not None:
        _bgm.TS_SCALE = a.ts_scale; put_back.append(f"TS_SCALE {a.ts_scale}")
    if a.ctx_striatum_scale is not None:
        _cn.PATHWAYS = [p_._replace(scale=a.ctx_striatum_scale) if (p_.dst_region == "basal_ganglia" and p_.dst_port == "cortex")
                        else p_ for p_ in _cn.PATHWAYS]
        put_back.append(f"cortex -> striatum scale {a.ctx_striatum_scale}")
    if a.no_shared_fanin:
        from brain.regions.base import Region as _R
        _orig_port = _R.port

        def _port(self, name, post, *args_, shared=False, **kw_):
            if name == "cortex" and str(getattr(self, "name", "")).endswith("basal_ganglia"):
                shared = False
            return _orig_port(self, name, post, *args_, shared=shared, **kw_)
        _R.port = _port
        put_back.append("shared fan-in off")
    if put_back:
        print("N6a run option (put back): " + "; ".join(put_back), flush=True)

    def make(**kw):
        return Brain(threads=a.threads, seed=a.seed, **kw)

    if a.powered:
        if a.test not in ("acetylcholine", "sleep"):
            raise SystemExit("--powered applies to --test acetylcholine or sleep")
        sds = tuple(int(x) for x in a.powered_seeds.split(",")) if a.powered_seeds else None
        ok = powered(a.test, lambda sd, **kw: Brain(threads=a.threads, seed=sd, **kw), os.path.join(HERE, "results"), seeds=sds)
        sys.exit(0 if ok else 1)
    names = ["stability", "acetylcholine", "sleep", "parkinson"] if a.test == "all" else [a.test]
    any_fail = False
    for name in names:
        print(f"\nwhole brain: {name}", flush=True)
        results, extra = [], []
        if name == "stability":
            res, b, lines = t_stability(make, a.tstop)
            results.append((Test("runs stably for the whole run", lambda m: res, "every population in range; no population drifting"), res))
            sig = t_signatures(b, 500, a.tstop)
            results.append((Test("regional signatures at the same time", lambda m: sig,
                                 "pallidal pacemaking 20-100 Hz CV<0.8; Purkinje simple 20-120 Hz + complex 0.2-4 Hz; dentate <3 Hz <50% active; cortex 0.3-20 Hz CV>0.25"), sig))
            extra = [f"        rates ({b.n_cells()} cells, {b.n_compartments()} compartments, {b.wall / 60:.0f} min):"] + lines
            with open(os.path.join("results", "brain_rates.txt"), "w") as f:
                f.write("\n".join(lines) + "\n")
        else:
            fn = {"acetylcholine": t_acetylcholine, "sleep": t_sleep, "parkinson": t_parkinson}[name]
            expect = {"acetylcholine": "acetylcholine level > 1.3; CA1 theta ratio up > 1.3x; cortex not less responsive",
                      "sleep": "level < 0.5; cortex more synchronous or relay spindle power up; relay bursting up",
                      "parkinson": "dopamine level < 0.3; GPi up > 8%; motor relay down > 10%"}[name]
            res = fn(make)
            results.append((Test(name, lambda m: res, expect), res))
        for test, res in results:
            print(f"  [{'OK ' if res.passed else 'OUT'}] {test.name:<40} {res.detail}\n        expected: {test.expect}", flush=True)
        ok = report(name, results, prefix="brain", figure=not a.no_figure, extra_lines=extra)
        any_fail |= not ok
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
