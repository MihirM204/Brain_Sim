"""N11 (review 20 Nov 2026, 07:50): is the volley noise a matter of size? The one-sided brain as run_task builds it, at rest (no
trial in the window, the task's background sensory input), learning off, dt 0.05, 4.5 s, measured 0.5-4.5 s; the scale comes
from BRAIN_SCALE. Per population of interest: cells; rate; absolute CV of the population rate in 400 ms windows and 50 ms bins,
each also / its counting value; mean pairwise correlation of spike counts in 50 ms bins (200 random pairs of active cells); and
the range check on every population. JSON to results/diag/N11_<name>.json.

    BRAIN_SCALE=2.0 BRAIN_DT=0.05 python brain/diag_scripts/n11_scale.py --seed 3 --name s2_seed3 --threads 5
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--name", required=True)
ap.add_argument("--threads", type=int, default=5)
ap.add_argument("--tstop", type=float, default=4500.0)
ap.add_argument("--cb", default="none", help="N13 (review 20 Nov 2026, 12:15): none, c1 .. c4 (run options)")
ap.add_argument("--knob", default="base", help="N12 (review 20 Nov 2026, 10:00): base, k1 .. k6 (run options; no model change)")
a = ap.parse_args()
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402
import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
import brain.run_task as rt  # noqa: E402
from brain.world import Task  # noqa: E402
from brain.regions.base import CONFIG  # noqa: E402

AREAS3 = ("association_cortex", "prefrontal_cortex", "motor_cortex")
from brain.regions.base import Region as _Region  # noqa: E402
cb_note = []
if a.cb in ("c1", "c4"):
    # Purkinje -> deep nuclei: 5x the fan-in at a fifth of the weight is not possible (24 Purkinje cells, each deep cell hears 8,
    # 40 > 24); the review's fallback: the largest fan-in that keeps the expected overlap between two deep cells (k / 24) under a
    # quarter: k = 5, with the weight x 8/5 so the mean inhibition is unchanged
    _orig_connect = _Region.connect

    def _connect(self, pre, post, *args_, **kw_):
        if kw_.get("label") == "purkinje->deep_nuclear":
            kw_["w"] = kw_["w"] * kw_["k"] / 5.0
            kw_["k"] = 5
        return _orig_connect(self, pre, post, *args_, **kw_)
    _Region.connect = _connect
    cb_note.append("Purkinje -> deep k 8 -> 5, w x1.6")
if a.cb in ("c2", "c4"):
    CONFIG["brainstem"]["pontine"] = CONFIG["brainstem"]["pontine"] * 4
    cb_note.append("pontine x4")
if a.cb == "c3":
    CONFIG["cerebellum"]["deep_nuclear"] = CONFIG["cerebellum"]["deep_nuclear"] * 4
    cb_note.append("deep nuclei x4")
from brain import connectome  # noqa: E402
opts = None
if a.knob in ("k1",):      # the sensory area's surround inhibition in the other three (AREA_OPTS also gives sensory g_col 8: not added)
    opts = {m: {"g_surround": 4.0} for m in AREAS3}
elif a.knob == "k3":    # every cortex -> cortex pathway (feedforward and feedback, scale 0.25) x0.5
    connectome.PATHWAYS = [p._replace(scale=p.scale * 0.5) if p.loop == "cortex-cortex" else p for p in connectome.PATHWAYS]
elif a.knob == "k4":    # the thalamic loops onto the three areas x0.5
    connectome.PATHWAYS = [p._replace(scale=p.scale * 0.5) if (p.src_region == "thalamus" and p.dst_region in AREAS3
                           and p.dst_port == "thalamus") else p for p in connectome.PATHWAYS]
POPS = {"motor_relay": ("L", "thalamus", "motor_relay"), "motor_l5": ("L", "motor_cortex", "l5"),
        "motor_l23": ("L", "motor_cortex", "l23"), "prefrontal_l23": ("L", "prefrontal_cortex", "l23"),
        "deep_nuclei": ("L", "cerebellum", "deep_nuclear"), "pontine": ("M", "brainstem", "pontine"),
        "gpi": ("L", "basal_ganglia", "gpi"), "sensory_l23": ("L", "sensory_cortex", "l23"),
        "sensory_l5": ("L", "sensory_cortex", "l5"), "association_l23": ("L", "association_cortex", "l23"),
        "association_l5": ("L", "association_cortex", "l5"), "prefrontal_l5": ("L", "prefrontal_cortex", "l5"),
        "md_relay": ("L", "thalamus", "mediodorsal_relay"), "granule": ("L", "cerebellum", "granule"),
        "golgi": ("L", "cerebellum", "golgi"), "purkinje": ("L", "cerebellum", "purkinje")}
task = Task(n_trials=1, seed=a.seed, t_first=a.tstop + 1000.0)      # no trial inside the window
b = Brain(modules=rt.MODULES_ONE_SIDE, sides=("L",), tstop=a.tstop, threads=a.threads, seed=a.seed, verbose=False,
          sensory_trains=task.sensory_trains(), sensory_groups=task.sensory_groups(), build_opts=opts)
nk = 0
for m in AREAS3:
    r_ = b.region("L", m)
    for lb, lst in r_.ncs.items():
        if a.knob == "k2" and lb.startswith("basket->pyramids"):        # basket -> pyramid inhibition x1.5
            for nc in lst:
                nc.weight[0] *= 1.5
            nk += len(lst)
        elif a.knob == "k5" and lb in ("noise E", "noise I"):          # pyramids' own noise: rate x2, weight x0.5
            for nc in lst:
                nc.weight[0] *= 0.5
                nc.pre().interval = nc.pre().interval / 2.0
            nk += len(lst)
        elif a.knob == "k6" and lb.startswith("l23->l23"):             # L2/3 recurrent excitation x0.5
            for nc in lst:
                nc.weight[0] *= 0.5
            nk += len(lst)
print(f"knob {a.knob}: {nk} NetCons changed after the build" if nk else f"knob {a.knob}", flush=True)
if a.knob in ("k2", "k5", "k6") and nk == 0:
    raise SystemExit("knob matched nothing")
b.run(a.tstop, show=False)
t0, t1 = 500.0, a.tstop
rng = np.random.default_rng(a.seed + 7)
out = {"_knob": a.knob, "_cb": a.cb, "_cb_note": "; ".join(cb_note) or "none",
       "_purkinje_per_deep": len(b.region("L", "cerebellum").ncs.get("purkinje->deep_nuclear", [])) / b.region("L", "cerebellum").pops["deep_nuclear"].n, "_scale": CONFIG["scale"], "_dt": CONFIG["simulation"]["dt"], "_seed": a.seed,
       "_cells": sum(p.n for r in b.regions.values() for p in r.pops.values()), "_wall": float(getattr(b, "wall", 0.0))}
for key, (side, mod, pn) in POPS.items():
    pop = b.region(side, mod).pops[pn]
    rate = float(np.mean(pop.rates(t0, t1)))
    d = {"n": pop.n, "rate": rate}
    for bin_ in (50.0, 400.0):
        e, r = pop.rate_trace(t0, t1, bin_)
        r = np.asarray(r, dtype=float)
        d[f"cv{int(bin_)}"] = float(r.std() / max(r.mean(), 1e-9))
        d[f"cnt{int(bin_)}"] = float(1 / np.sqrt(max(pop.n * rate * bin_ / 1000.0, 1e-9)))
    t, ids = pop.spikes(t0, t1)
    nb = int((t1 - t0) // 50.0)
    counts = np.zeros((pop.n, nb))
    np.add.at(counts, (ids, np.minimum(((t - t0) // 50.0).astype(int), nb - 1)), 1)
    act = np.where(counts.sum(1) > 0)[0]
    cs = []
    if len(act) > 1:
        for _ in range(200):
            i, j = rng.choice(act, 2, replace=False)
            if counts[i].std() > 0 and counts[j].std() > 0:
                cs.append(np.corrcoef(counts[i], counts[j])[0, 1])
    d["pair_r50"] = float(np.mean(cs)) if cs else float("nan")
    d["active_frac"] = float(len(act) / pop.n)
    out[key] = d
ok, lines = b.health_lines(t0, t1)
out["_range_ok"] = bool(ok)
out["_out_of_range"] = [ln.split()[1] for ln in lines if ln.strip().startswith("OUT")]
json.dump(out, open(os.path.join(HERE, "results", "diag", f"N11_{a.name}.json"), "w"), indent=1)
print(f"N11 {a.name}: {out['_cells']} cells, dt {out['_dt']}, range {'OK' if ok else 'OUT: ' + ', '.join(out['_out_of_range'])}; "
      + "; ".join(f"{k} CV400 {out[k]['cv400']:.2f} ({out[k]['cv400'] / out[k]['cnt400']:.1f}x)" for k in ("motor_relay", "motor_l5")), flush=True)
