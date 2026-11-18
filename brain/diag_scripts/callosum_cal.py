"""Callosum calibration (review 18 Nov 2026, 13:25, T3): one seed, both sensory cortices, 10 s, with the callosum at
g_callosal = G (or without it), the powered test's measure (mean L/R L2/3 cross-correlation, 5 ms bins, lags within
+-10 ms) and every layer's health. One run per process so the runs can go side by side:

    python brain/diag_scripts/callosum_cal.py --g 4 --threads 2        # with the callosum, g_callosal 4
    python brain/diag_scripts/callosum_cal.py --without --threads 2    # without (does not depend on g)
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402

import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
from brain.regions.base import CONFIG  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--g", type=float, default=1.0)
ap.add_argument("--without", action="store_true")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--ms", type=float, default=10000.0)
ap.add_argument("--threads", type=int, default=2)
a = ap.parse_args()
t0, t1 = 500.0, a.ms
b = Brain(modules=["sensory_cortex"], sides=("L", "R"), loops=[] if a.without else ["callosum"], tstop=t1, seed=a.seed,
          threads=a.threads, verbose=False, build_opts={"sensory_cortex": {"g_callosal": a.g}})
b.run(t1, show=False)
L = b.region("L", "sensory_cortex").pops["l23"]
R = b.region("R", "sensory_cortex").pops["l23"]
_, fl = L.rate_trace(t0, t1, 5)
_, fr = R.rate_trace(t0, t1, 5)
fl, fr = (fl - fl.mean()) / fl.std(), (fr - fr.mean()) / fr.std()
xc = float(np.mean([np.mean(fl[max(0, -k):len(fl) - max(0, k)] * fr[max(0, k):len(fr) - max(0, -k)]) for k in range(-2, 3)]))
ok, lines = b.health_lines(t0, t1)
print(f"{'without' if a.without else f'with g_callosal {a.g:g}'}  seed {a.seed}  dt {CONFIG['simulation']['dt']}: "
      f"cross-correlation {xc:.3f}; L2/3 L {L.rates(t0, t1).mean():.1f} / R {R.rates(t0, t1).mean():.1f} Hz; "
      f"every layer in range: {ok}", flush=True)
if not ok:
    print("\n".join(ln for ln in lines if ln.strip().startswith("OUT")))
