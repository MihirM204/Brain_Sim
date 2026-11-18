"""N6b (review 19 Nov 2026, 03:05): the waking-state table. Builds the two-sided whole brain the run_brain tests build,
runs only the waking half (2 s; measured over 500-2000 ms, as the tests' first half), with the same put-back options as
run_brain (N6a), and writes every population's mean rate, CA3 / CA1 theta ratio, per relay nucleus (sensory, motor,
mediodorsal) the spindle-band power and burst fraction, GPi rate per channel and D1 / D2 rate per channel, to JSON.
`--compare A.json B.json` lists every quantity that differs by more than 20%.

    python brain/diag_scripts/n6b_state.py --name head --threads 5
    python brain/diag_scripts/n6b_state.py --name PLoff --parallel-loops off --threads 5
    python brain/diag_scripts/n6b_state.py --compare head.json PLoff.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "results", "diag")
ap = argparse.ArgumentParser()
ap.add_argument("--name", default=None)
ap.add_argument("--threads", type=int, default=5)
ap.add_argument("--parallel-loops", choices=["on", "off"], default=None)
ap.add_argument("--lat-w", type=float, default=None)
ap.add_argument("--ts-scale", type=float, default=None)
ap.add_argument("--ctx-striatum-scale", type=float, default=None)
ap.add_argument("--no-shared-fanin", action="store_true")
ap.add_argument("--compare", nargs=2, default=None)
a = ap.parse_args()

if a.compare:
    A, B = (json.load(open(p if os.path.isabs(p) else os.path.join(OUT, p))) for p in a.compare)
    rows = []
    for k in sorted(set(A) & set(B)):
        x, y = A[k], B[k]
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            continue
        base = max(abs(x), 1e-6)
        if abs(y - x) / base > 0.20 and max(abs(x), abs(y)) > 0.05:
            rows.append((abs(y - x) / base, k, x, y))
    print(f"quantities that differ by > 20% between {a.compare[0]} and {a.compare[1]} ({len(rows)}):")
    for d, k, x, y in sorted(rows, reverse=True):
        print(f"  {k:<48} {x:9.3f} -> {y:9.3f}  ({100 * (y - x) / max(abs(x), 1e-6):+.0f}%)")
    sys.exit(0)

os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402

import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
from brain.regions import basal_ganglia as bgm  # noqa: E402
from brain import connectome as cn  # noqa: E402
from brain.regions.hippocampus import _theta  # noqa: E402
from brain.regions.thalamus import _burst_fraction  # noqa: E402
from brain.regions.base import CONFIG  # noqa: E402

put = []
if a.parallel_loops:
    bgm.PARALLEL_LOOPS = a.parallel_loops == "on"; put.append(f"PARALLEL_LOOPS {bgm.PARALLEL_LOOPS}")
if a.lat_w is not None:
    bgm.LAT_W = a.lat_w; put.append(f"LAT_W {a.lat_w}")
if a.ts_scale is not None:
    bgm.TS_SCALE = a.ts_scale; put.append(f"TS_SCALE {a.ts_scale}")
if a.ctx_striatum_scale is not None:
    cn.PATHWAYS = [p._replace(scale=a.ctx_striatum_scale) if (p.dst_region == "basal_ganglia" and p.dst_port == "cortex")
                   else p for p in cn.PATHWAYS]
    put.append(f"cortex -> striatum scale {a.ctx_striatum_scale}")
if a.no_shared_fanin:
    from brain.regions.base import Region as _R
    _orig = _R.port

    def _port(self, name, post, *args_, shared=False, **kw_):
        if name == "cortex" and str(getattr(self, "name", "")).endswith("basal_ganglia"):
            shared = False
        return _orig(self, name, post, *args_, shared=shared, **kw_)
    _R.port = _port
    put.append("shared fan-in off")


def spindle_power(pop, t0, t1):          # as run_brain._spindle_power
    e, r = pop.rate_trace(t0, t1, 5.0)
    r = r - r.mean()
    ps = np.abs(np.fft.rfft(r)) ** 2
    f = np.fft.rfftfreq(len(r), 0.005)
    return float(ps[(f >= 7) & (f <= 14)].mean() / max(ps[(f >= 2) & (f <= 60)].mean(), 1e-9))


t0, t1 = 500.0, 2000.0
b = Brain(threads=a.threads, tstop=t1)
b.run(t1)
out = {"_put_back": "; ".join(put) or "none (HEAD)", "_dt": CONFIG["simulation"]["dt"]}
for (side, mod), r in b.regions.items():
    for name, pop in r.pops.items():
        out[f"rate {side}.{mod}.{name}"] = float(pop.rates(t0, t1).mean())
for side in b.sides:
    hp = b.region(side, "hippocampus")
    for p in ("ca3", "ca1"):
        out[f"theta {side}.{p}"] = float(_theta(hp.pops[p], t0, t1)[1])
    th = b.region(side, "thalamus")
    for nuc in ("sensory_relay", "motor_relay", "mediodorsal_relay"):
        pop = th.pops[nuc]
        out[f"spindle {side}.{nuc}"] = spindle_power(pop, t0, t1)
        out[f"burst {side}.{nuc}"] = float(_burst_fraction(pop, t0, t1))
    bg = b.region(side, "basal_ganglia")
    for c in range(len(bg.channels)):
        ch = bg.channels[c]
        out[f"GPi ch{c} {side}"] = float(np.asarray(bg.pops["gpi"].rates(t0, t1))[ch["gpi"]].mean())
        out[f"D1 ch{c} {side}"] = float(np.asarray(bg.pops["msn_d1"].rates(t0, t1))[ch["msn_d1"]].mean())
        out[f"D2 ch{c} {side}"] = float(np.asarray(bg.pops["msn_d2"].rates(t0, t1))[ch["msn_d2"]].mean())
name = a.name or "state"
json.dump(out, open(os.path.join(OUT, f"N6b_{name}.json"), "w"), indent=1)
print(f"N6b state {name} ({out['_put_back']}, dt {out['_dt']}): written diag/N6b_{name}.json")
