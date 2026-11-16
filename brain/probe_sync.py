"""Probe (S-D preparation, 16 Nov 2026): where does the cortical synchrony come from?

In the full one-sided brain, motor L5 at rest has a population Fano factor of ~39 (5 ms bins; 1 = Poisson,
which is what the striatum bench feeds), prefrontal ~17, sensory ~6, and the striatum is active between trials.
This builds a few module sets with the task's sensory input (no trials' stimuli needed: background only),
runs them and prints, per area, the L5 rate, its population Fano factor, and the striatal rest rates.

    python brain/probe_sync.py --sets motor,motor_thal,motor_loop,reduced,full --ms 3000 --threads 5
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
_sc = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--scale" or x.startswith("--scale=")), None)
os.environ["BRAIN_SCALE"] = str(float(_sc or 1.0))

import gc  # noqa: E402
import numpy as np  # noqa: E402

import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
from brain.world import Task  # noqa: E402

SETS = {
    "motor": ["motor_cortex"],
    "motor_thal": ["thalamus", "motor_cortex"],
    "motor_loop": ["brainstem", "thalamus", "basal_ganglia", "motor_cortex"],
    "reduced": ["brainstem", "thalamus", "basal_ganglia", "sensory_cortex", "motor_cortex"],
    "full": ["brainstem", "cerebellum", "thalamus", "basal_ganglia", "hippocampus", "sensory_cortex",
             "association_cortex", "prefrontal_cortex", "motor_cortex"],
}


def fano(pop, t0, t1, bin_ms=5.0):
    t, _ = pop.spikes(t0, t1)
    cnt, _ = np.histogram(np.asarray(t), np.arange(t0, t1 + bin_ms, bin_ms))
    return float(cnt.var() / cnt.mean()) if cnt.mean() > 0 else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--sets", default="motor,motor_thal,motor_loop,reduced,full")
    ap.add_argument("--ms", type=float, default=3000.0)
    ap.add_argument("--threads", type=int, default=5)
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--tc", type=float, default=None, help="motor relay -> motor cortex pathway scale (model 2.0)")
    ap.add_argument("--compete", type=float, default=None, help="motor cortex g_compete (model 2.0)")
    ap.add_argument("--drop", default="", help="modules to leave out of every set, comma list")
    ap.add_argument("--cb", type=float, default=None, help="cerebellum deep nuclei -> motor thalamus pathway scale (model 1.0)")
    a = ap.parse_args()
    from brain import connectome
    if a.tc is not None:
        connectome.PATHWAYS = [p._replace(scale=a.tc) if (p.src_pop == "motor_relay" and p.dst_region == "motor_cortex")
                               else p for p in connectome.PATHWAYS]
    if a.cb is not None:
        connectome.PATHWAYS = [p._replace(scale=a.cb) if (p.src_pop == "deep_nuclear" and p.dst_port == "cerebellar_motor")
                               else p for p in connectome.PATHWAYS]
    opts = {"motor_cortex": {"g_compete": a.compete}} if a.compete is not None else None
    drop = set(x for x in a.drop.split(",") if x)
    print(f"knobs: cb {a.cb if a.cb is not None else 'model'}, tc {a.tc if a.tc is not None else 'model'}, g_compete {a.compete if a.compete is not None else 'model'}, "
          f"dropped {sorted(drop) or '-'}", flush=True)
    t0, t1 = 500.0, a.ms
    for name in a.sets.split(","):
        gc.collect()
        task = Task(n_trials=1, seed=a.seed, t_first=a.ms + 1000.0)     # the one trial starts after the run: rest only
        mods = [m for m in SETS[name] if m not in drop]
        b = Brain(modules=mods, sides=("L",), tstop=a.ms, threads=a.threads, seed=a.seed, verbose=False, build_opts=opts,
                  sensory_trains=task.sensory_trains() if "thalamus" in mods else None,
                  sensory_groups=task.sensory_groups() if "thalamus" in mods else None)
        b.run(a.ms, show=False)
        parts = []
        for m in ("motor_cortex", "prefrontal_cortex", "association_cortex", "sensory_cortex"):
            r = b.region("L", m)
            if r is not None:
                l5 = r.pops["l5"]
                parts.append(f"{m.split('_')[0]} L5 {l5.rates(t0, t1).mean():.1f} Hz Fano {fano(l5, t0, t1):.1f}")
        th = b.region("L", "thalamus")
        if th is not None:
            for pn, pp in th.pops.items():
                parts.append(f"{pn.replace('_', ' ')} {pp.rates(t0, t1).mean():.1f} Hz Fano {fano(pp, t0, t1):.1f}")
        cb = b.region("R", "cerebellum") or b.region("L", "cerebellum")
        if cb is not None:
            dn = cb.pops["deep_nuclear"]
            parts.append(f"deep nuclear {dn.rates(t0, t1).mean():.1f} Hz Fano {fano(dn, t0, t1):.1f}")
        bg = b.region("L", "basal_ganglia")
        if bg is not None:
            parts.append(f"D1 {bg.pops['msn_d1'].rates(t0, t1).mean():.2f} Fano {fano(bg.pops['msn_d1'], t0, t1):.1f}, "
                         f"D2 {bg.pops['msn_d2'].rates(t0, t1).mean():.2f}, GPi {bg.pops['gpi'].rates(t0, t1).mean():.0f} "
                         f"Fano {fano(bg.pops['gpi'], t0, t1):.1f}")
        print(f"{name:<11} ({', '.join(mods)}): " + "; ".join(parts), flush=True)
        del b


if __name__ == "__main__":
    main()
