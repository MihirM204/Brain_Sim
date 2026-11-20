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
a = ap.parse_args()
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402
import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
import brain.run_task as rt  # noqa: E402
from brain.world import Task  # noqa: E402
from brain.regions.base import CONFIG  # noqa: E402

POPS = {"motor_relay": ("L", "thalamus", "motor_relay"), "motor_l5": ("L", "motor_cortex", "l5"),
        "motor_l23": ("L", "motor_cortex", "l23"), "prefrontal_l23": ("L", "prefrontal_cortex", "l23"),
        "deep_nuclei": ("L", "cerebellum", "deep_nuclear"), "pontine": ("M", "brainstem", "pontine"),
        "gpi": ("L", "basal_ganglia", "gpi"), "sensory_l23": ("L", "sensory_cortex", "l23")}
task = Task(n_trials=1, seed=a.seed, t_first=a.tstop + 1000.0)      # no trial inside the window
b = Brain(modules=rt.MODULES_ONE_SIDE, sides=("L",), tstop=a.tstop, threads=a.threads, seed=a.seed, verbose=False,
          sensory_trains=task.sensory_trains(), sensory_groups=task.sensory_groups())
b.run(a.tstop, show=False)
t0, t1 = 500.0, a.tstop
rng = np.random.default_rng(a.seed + 7)
out = {"_scale": CONFIG["scale"], "_dt": CONFIG["simulation"]["dt"], "_seed": a.seed,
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
