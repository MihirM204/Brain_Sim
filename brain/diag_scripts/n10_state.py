"""N10 (review 20 Nov 2026, 06:00): the waking-state synchrony table of the two-sided brain at any commit. Self-contained (uses
only Brain(threads, tstop), pop.rates, pop.rate_trace), so it runs unchanged in a worktree at an older commit:

    BRAIN_SCALE=1.0 BRAIN_DT=0.05 python n10_state.py --root ../brain-sim-bisect --name 01328b2 --threads 5

4 s, no stimulus; measured over 500-4000 ms, side L (R reported for cortex). Per population: rate; CV of the population count
in 50 ms bins and in 400 ms windows with their counting values (1 / sqrt(n * rate * bin)); and run_brain's "cortex synchrony"
(sensory L2/3, CV of the 10 ms count, 500-2000 ms, mean of L and R) for continuity. Writes results/diag/N10_<name>.json in the
repo this script lives in.
"""
import argparse, json, os, sys
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True)
ap.add_argument("--name", required=True)
ap.add_argument("--threads", type=int, default=5)
ap.add_argument("--tstop", type=float, default=4000.0)
a = ap.parse_args()
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "diag")
root = os.path.abspath(a.root)
os.chdir(os.path.join(root, "brain"))
sys.path.insert(0, root)
import numpy as np  # noqa: E402
import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
from brain.regions.base import CONFIG  # noqa: E402

b = Brain(threads=a.threads, tstop=a.tstop)
b.run(a.tstop)
t0, t1 = 500.0, a.tstop


def stats(pop):
    out = {"n": pop.n, "rate": float(np.mean(pop.rates(t0, t1)))}
    for bin_ in (50.0, 400.0):
        e, r = pop.rate_trace(t0, t1, bin_)
        r = np.asarray(r, dtype=float)
        out[f"cv{int(bin_)}"] = float(r.std() / max(r.mean(), 1e-9))
        out[f"cnt{int(bin_)}"] = float(1 / np.sqrt(max(pop.n * out["rate"] * bin_ / 1000.0, 1e-9)))
    return out


res = {"_commit_root": root, "_dt": CONFIG["simulation"]["dt"], "_cells": sum(p.n for r in b.regions.values() for p in r.pops.values())}
for (side, mod), r in b.regions.items():
    for name, pop in r.pops.items():
        res[f"{side}.{mod}.{name}"] = stats(pop)


def sync10(pop):
    e, r = pop.rate_trace(500.0, 2000.0, 10.0)
    return float(r.std() / max(r.mean(), 1e-3))


res["_cortex_synchrony_run_brain"] = float(np.mean([sync10(b.region(s, "sensory_cortex").pops["l23"]) for s in b.sides]))
json.dump(res, open(os.path.join(OUT, f"N10_{a.name}.json"), "w"), indent=1)
print(f"N10 {a.name}: written N10_{a.name}.json; dt {res['_dt']}; cortex synchrony (run_brain) {res['_cortex_synchrony_run_brain']:.2f}", flush=True)
