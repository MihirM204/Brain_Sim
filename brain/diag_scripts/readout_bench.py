"""N8 (review 19 Nov 2026, 21:00): a bench of the motor read-out. The motor_cortex region at scale 1.0 as its region test
builds it (generated background; its own generated thalamic trains silenced), with the "thalamus" port fed by two groups of
60 spike sources, one per relay half, wired half to half as connectome lines 44-45 wire the motor relay (scale = --tc,
model 2.0). A trial = 600 ms with both groups at the resting relay rate (3 Hz), then 400 ms with the winner group at W and
the other at L, the winner side alternating; --trials trials. Prints one JSON line per run: L5 rest rate, winner / loser L5
rates, geometric mean ratio, SD of the log, distance to 1.15 in SDs, rest-window splits (400 ms before each response window).
Measures only; no model change.

    python brain/diag_scripts/readout_bench.py --w 5.5 --l 1.9 --name cal --threads 1
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--w", type=float, default=5.5)
ap.add_argument("--l", type=float, default=1.9)
ap.add_argument("--rest", type=float, default=3.0)
ap.add_argument("--compete", type=float, default=None, help="g_compete (model 2.0)")
ap.add_argument("--tc", type=float, default=2.0, help="relay -> motor cortex scale (connectome 2.0)")
ap.add_argument("--l5x", type=float, default=1.0, help="L5 cell count factor")
ap.add_argument("--bg", type=float, default=1.0,
                help="factor on the generated excitatory background: the cortical trains (5 Hz) and the pyramids' 'noise E' (40 Hz)")
ap.add_argument("--basket-x", type=float, default=1.0, help="B1: factor on basket -> L5 (own channel) and basket -> pyramids weights")
ap.add_argument("--leak-x", type=float, default=1.0, help="B2: factor on the L5 cells' leak (pas) conductance")
ap.add_argument("--drive-table", action="store_true", help="the slow per-source table of the calibration (N8)")
ap.add_argument("--trials", type=int, default=64)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--threads", type=int, default=1)
ap.add_argument("--name", default="run")
a = ap.parse_args()

import progress  # noqa: E402,F401
from brain.regions.base import CONFIG, Region  # noqa: E402
from brain.regions import cortex  # noqa: E402

if a.l5x != 1.0:
    CONFIG["motor_cortex"]["l5"] = int(round(CONFIG["motor_cortex"]["l5"] * a.l5x))
T_SETTLE, T_TRIAL, T_REST, N_SRC = 500.0, 1000.0, 600.0, 60
tstop = T_SETTLE + a.trials * T_TRIAL
kw = dict(name="motor_cortex", threads=a.threads, seed=a.seed, tstop=tstop, generated=True,
          thalamic_rate_fn=lambda t: 0.0, cortical_rate_fn=lambda t: 5.0 * a.bg)
if a.compete is not None:
    kw["g_compete"] = a.compete
r = cortex.build(**kw)
win_side = [k % 2 for k in range(a.trials)]          # 0: half 0 wins, 1: half 1 wins


def rate_fn(group):
    def fn(t):
        if t < T_SETTLE:
            return a.rest
        k = int((t - T_SETTLE) // T_TRIAL)
        if k >= a.trials:
            return a.rest
        if (t - T_SETTLE) - k * T_TRIAL < T_REST:
            return a.rest
        return a.w if win_side[k] == group else a.l
    return fn


put = []
if a.basket_x != 1.0:
    nb = 0
    for label, lst in r.ncs.items():
        if label == "basket->l5 (own channel)" or label.startswith("basket->pyramids"):
            for nc_ in lst:
                nc_.weight[0] *= a.basket_x
            nb += len(lst)
    put.append(f"basket -> pyramid weights x{a.basket_x} ({nb} NetCons)")
if a.leak_x != 1.0:
    for c_ in r.pops["l5"].cells:
        for sec in c_.all:
            for seg in sec:
                if hasattr(seg, "pas"):
                    seg.pas.g *= a.leak_x
    put.append(f"L5 leak x{a.leak_x}")
if a.bg != 1.0:
    for nc_ in r.ncs.get("noise E", []):
        st_ = nc_.pre()
        st_.interval = st_.interval / a.bg
    put.append(f"excitatory background x{a.bg}")
if put:
    print("bench options: " + "; ".join(put), flush=True)
rng = np.random.default_rng(a.seed + 99)
groups = [[r.spike_source(Region.modulated_times(rng, rate_fn(g), 0, tstop)) for _ in range(N_SRC)] for g in (0, 1)]
for s in r.ports["thalamus"]:
    halves = np.array_split(np.arange(s["post"].n), 2)
    for g in (0, 1):
        r.drive(s["post"], groups[g], w=s["w"] * a.tc, kind=s["kind"], target=s["target"], k=s["k"], delay=s["delay"],
                label=f"relay half {g}->{s['label']}", post_idx=halves[g], syn=s.get("syn"))
r.run(tstop, show=False)
l5 = r.pops["l5"]
mh = np.array_split(np.arange(l5.n), 2)
lr, winr, losr, splits, rest = [], [], [], 0, []
for k in range(a.trials):
    t0 = T_SETTLE + k * T_TRIAL
    rr = np.asarray(l5.rates(t0 + T_REST, t0 + T_TRIAL))
    w_, o_ = rr[mh[win_side[k]]].mean(), rr[mh[1 - win_side[k]]].mean()
    winr.append(w_); losr.append(o_)
    lr.append(math.log(max(w_, 1e-3) / max(o_, 1e-3)))
    rs = np.asarray(l5.rates(t0 + T_REST - 400.0, t0 + T_REST))
    x0, x1 = rs[mh[0]].mean(), rs[mh[1]].mean()
    splits += max(x0, x1) >= 1.15 * max(min(x0, x1), 1e-3)
    rest.append(rs.mean())
mu, sd = float(np.mean(lr)), float(np.std(lr, ddof=1))
out = dict(name=a.name, W=a.w, L=a.l, compete=a.compete if a.compete is not None else 2.0, tc=a.tc, l5x=a.l5x, bg=a.bg,
           trials=a.trials, l5_cells=l5.n, l5_rest=float(np.mean(rest)), winner=float(np.mean(winr)), loser=float(np.mean(losr)),
           ratio=math.exp(mu), sd_log=sd, distance=(mu - math.log(1.15)) / sd if sd > 0 else float("nan"),
           under=float(np.mean(np.array(lr) < math.log(1.15))), rest_splits=splits / a.trials,
           dt=CONFIG["simulation"]["dt"], seed=a.seed)

# conductance budget onto L5 (uS*Hz per cell: sum of weight x presynaptic rate, every input including the generated ones),
# excitatory and inhibitory, winner / loser half in the response window and the whole population in the rest window
sec2cell = {}
for j_, c_ in enumerate(l5.cells):
    for sec in c_.all:
        sec2cell[sec.name()] = j_
half_of = np.zeros(l5.n, dtype=int); half_of[mh[1]] = 1
queued = {nc_.hname(): np.asarray(tt) for nc_, tt in getattr(r, "_queued", [])}
win_edges = [(T_SETTLE + k * T_TRIAL + T_REST, T_SETTLE + (k + 1) * T_TRIAL) for k in range(a.trials)]
rest_edges = [(t1_ - T_TRIAL + T_REST - 400.0, t1_ - T_TRIAL + T_REST) for _, t1_ in win_edges]
pop_rates = {}
bud = dict(Ew=0.0, Eo=0.0, Iw=0.0, Io=0.0, Erest=0.0, Irest=0.0)
for label, lst in r.ncs.items():
    meta = r.nc_meta.get(label)
    for q, nc_ in enumerate(lst):
        syn_ = nc_.syn()
        j_ = sec2cell.get(syn_.get_segment().sec.name())
        if j_ is None:
            continue
        inh = getattr(syn_, "e", 0.0) < -40.0
        w_ = nc_.weight[0]
        pre = nc_.pre()
        if nc_.hname() in queued:
            tt = queued[nc_.hname()]
            rw = np.array([np.searchsorted(tt, b) - np.searchsorted(tt, a_) for a_, b in win_edges]) / 0.4
            rr0 = np.array([np.searchsorted(tt, b) - np.searchsorted(tt, a_) for a_, b in rest_edges]) / 0.4
        elif pre is not None and pre.hname().startswith("NetStim"):
            rw = rr0 = np.full(a.trials, 1000.0 / pre.interval)
        elif meta is not None and len(meta) == len(lst):
            pp, i_ = meta[q][0], meta[q][1]
            if id(pp) not in pop_rates:
                pop_rates[id(pp)] = (np.array([np.asarray(pp.rates(*e)) for e in win_edges]),
                                     np.array([np.asarray(pp.rates(*e)) for e in rest_edges]))
            rw, rr0 = pop_rates[id(pp)][0][:, i_], pop_rates[id(pp)][1][:, i_]
        else:
            continue
        hw = np.array([half_of[j_] == win_side[k] for k in range(a.trials)])
        key = "I" if inh else "E"
        bud[key + "w"] += w_ * rw[hw].sum()
        bud[key + "o"] += w_ * rw[~hw].sum()
        bud[key + "rest"] += w_ * rr0.sum()
nh = l5.n / 2 * a.trials
budget = dict(E_winner=bud["Ew"] / nh, E_loser=bud["Eo"] / nh, I_winner=bud["Iw"] / nh, I_loser=bud["Io"] / nh,
              E_rest=bud["Erest"] / (l5.n * a.trials), I_rest=bud["Irest"] / (l5.n * a.trials))
out["budget"] = budget
out["options"] = "; ".join(put) or "default"
print("N8 " + json.dumps(out), flush=True)
print(f"conductance budget onto L5 (uS*Hz per cell): rest E {budget['E_rest']:.3f} I {budget['I_rest']:.3f}; response window "
      f"winner E {budget['E_winner']:.3f} I {budget['I_winner']:.3f}, loser E {budget['E_loser']:.3f} I {budget['I_loser']:.3f}", flush=True)
if not a.drive_table:
    sys.exit(0)

# drive onto the L5 halves by source in the response window (uS*Hz per cell, inhibitory negative), winner / loser: the same
# readout as probe_decision --relay-drive, so the bench's inputs can be set beside the brain's (N3 tables)
src_rates = {}
acc = {}
for label, lst in r.ncs.items():
    meta = r.nc_meta.get(label)
    if not meta or len(meta) != len(lst):
        continue
    for k in range(a.trials):
        t0 = T_SETTLE + k * T_TRIAL
        w_half = set(mh[win_side[k]].tolist())
        for nc_, m in zip(lst, meta):
            if m[2] is not l5:
                continue
            pp = m[0]
            key = (id(pp), k)
            if key not in src_rates:
                src_rates[key] = np.asarray(pp.rates(t0 + T_REST, t0 + T_TRIAL)) if hasattr(pp, "rates") else None
            rr_ = src_rates[key]
            if rr_ is None:
                continue
            sign = -1.0 if getattr(pp, "kind", "E") == "I" else 1.0
            v = nc_.weight[0] * rr_[m[1]] * sign
            a_ = acc.setdefault(label, np.zeros(2))
            a_[0 if m[3] in w_half else 1] += v
n_half = np.array([len(mh[0]), len(mh[1])]) * a.trials
print("drive onto the L5 halves, response window (winner / loser, uS*Hz per cell; generated sources not counted):")
for label, v in sorted(acc.items()):
    v = v / n_half
    if max(abs(v)) > 1e-4:
        print(f"  {label:<55} {v[0]:+8.3f} / {v[1]:+8.3f}")
rr23 = r.pops["l23"]
h23 = np.array_split(np.arange(rr23.n), 2)
w23 = np.mean([np.asarray(rr23.rates(T_SETTLE + k * T_TRIAL + T_REST, T_SETTLE + (k + 1) * T_TRIAL))[h23[win_side[k]]].mean() for k in range(a.trials)])
o23 = np.mean([np.asarray(rr23.rates(T_SETTLE + k * T_TRIAL + T_REST, T_SETTLE + (k + 1) * T_TRIAL))[h23[1 - win_side[k]]].mean() for k in range(a.trials)])
print(f"L2/3 winner / loser half {w23:.2f} / {o23:.2f} Hz; basket {r.pops['basket'].rates(T_SETTLE, tstop).mean():.2f} Hz")
