"""N4 (review 18 Nov 2026, 22:10): the one-sided brain as run_task builds it (seed 1), 3 s of the task's background
input, no learning: prints the number of NetCons on callosal ports and every population's mean rate over 500-3000 ms
to JSON, so the rates with the same-side callosal loop (main) and without it (branch fix-onesided) can be compared.

    python brain/diag_scripts/onesided_rates.py --out rates_X.json --threads 5
    python brain/diag_scripts/onesided_rates.py --compare rates_main.json rates_branch.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=None)
ap.add_argument("--threads", type=int, default=5)
ap.add_argument("--compare", nargs=2, default=None)
a = ap.parse_args()
if a.compare:
    A, B = (json.load(open(p)) for p in a.compare)
    print(f"callosal NetCons: {A['_callosal']} vs {B['_callosal']}")
    rows = [(abs(B[k] - A[k]) / max(A[k], 1e-6), k, A[k], B[k]) for k in A if not k.startswith("_") and k in B]
    big = [r for r in rows if r[0] > 0.10 and max(r[2], r[3]) > 0.1]
    print(f"populations whose rate moves by > 10% ({len(big)} of {len(rows)}):")
    for d, k, x, y in sorted(big, reverse=True):
        print(f"  {k:<40} {x:7.2f} -> {y:7.2f} Hz ({100 * (y - x) / max(x, 1e-6):+.0f}%)")
    sys.exit(0)
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
import brain.run_task as rt  # noqa: E402
from brain.world import Task  # noqa: E402

task = Task(n_trials=1, seed=1, t_first=5000.0)       # no trial in the window: background input only
b = Brain(modules=rt.MODULES_ONE_SIDE, sides=("L",), tstop=3000.0, threads=a.threads, seed=1, verbose=False,
          sensory_trains=task.sensory_trains(), sensory_groups=task.sensory_groups())
n_cal = sum(len(lst) for r in b.regions.values() for lb, lst in r.ncs.items() if "callosal" in lb)
b.run(3000.0, show=False)
out = {"_callosal": n_cal}
for (side, mod), r in b.regions.items():
    for name, pop in r.pops.items():
        out[f"{side}.{mod}.{name}"] = float(pop.rates(500.0, 3000.0).mean())
json.dump(out, open(a.out or "rates.json", "w"), indent=1)
print(f"callosal NetCons {n_cal}; {len(out) - 1} populations written to {a.out}")
