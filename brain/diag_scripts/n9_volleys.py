"""N9 (review 20 Nov 2026, 01:45): which link makes the waking volleys of motor thalamus and motor cortex? The smallest
assembly: thalamus + motor_cortex, one side (as the one-sided brain: the same-side callosal loop of main is included),
with the pallidal and cerebellar inputs to the motor relay generated at their brain rates (GPi action channels 59 Hz,
deep nuclei 24 Hz) and the prefrontal feedforward input to motor cortex generated at the drive it has in the brain
(0.25 x prefrontal L2/3 13.5 Hz). Every other unfed port gets the assembly's usual stand-in. Run options scale NetCons
after wiring (no model change):
    --scale "LABEL[|PRE|POST]=FACTOR"   (repeatable; PRE / POST restrict to those populations)
    --arousal A                          (thalamus arousal at build; 1.0 = the build default, 'awake')
Prints one JSON line: relay and L5 rates, relay CV of the population rate in 50 ms bins and over 400 ms windows with
their counting values, relay - L5 correlation (50 ms bins, zero lag), the largest spectral peak (relay, 2-60 Hz).

    python brain/diag_scripts/n9_volleys.py --name base --threads 1
    python brain/diag_scripts/n9_volleys.py --name a --scale "reticular->relay (GABA-A)|reticular|motor_relay=0.25"
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="run")
ap.add_argument("--scale", action="append", default=[])
ap.add_argument("--arousal", type=float, default=None)
ap.add_argument("--pathway", action="append", default=[], help="SRC_POP:DST_PORT:field=value[,field=value]: edit connectome pathways "
                "before the build (fields k, scale, delay=lo-hi)")
ap.add_argument("--stim-rate", action="append", default=[], help="LABEL=FACTOR: multiply the rate of that label's NetStims")
ap.add_argument("--gen", action="append", default=[], help="MODULE:PORT:N:RATE: also feed that port N generated Poisson trains at RATE "
                "(with --scale on the real pathway set to 0: the input-swap test)")
ap.add_argument("--gpi", type=float, default=59.0)
ap.add_argument("--deep", type=float, default=24.4)
ap.add_argument("--ff", type=float, default=0.25 * 13.5)
ap.add_argument("--tstop", type=float, default=6000.0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--threads", type=int, default=1)
ap.add_argument("--extra-modules", default="", help="comma list of modules added to thalamus + motor_cortex (e.g. brainstem)")
a = ap.parse_args()

import progress  # noqa: E402,F401
from brain.assembly import Brain  # noqa: E402
from brain.regions.base import CONFIG  # noqa: E402
from brain import connectome  # noqa: E402

pre_done = []
for spec in a.pathway:
    sp, port, fields = spec.split(":", 2)
    kv = {}
    for f_ in fields.split(","):
        k_, v_ = f_.split("=")
        kv[k_] = tuple(float(x) for x in v_.split("-")) if k_ == "delay" and "-" in v_ else (int(v_) if k_ == "k" else float(v_))
    hit = 0
    new = []
    for p_ in connectome.PATHWAYS:
        if p_.src_pop == sp and p_.dst_port == port:
            kv2 = dict(kv)
            if "scale" in kv2:
                kv2["scale"] = p_.scale * kv2["scale"]
            p_ = p_._replace(**kv2); hit += 1
        new.append(p_)
    if not hit:
        raise SystemExit(f"--pathway {spec}: no pathway matched")
    connectome.PATHWAYS = new
    pre_done.append(f"pathway {sp}->{port} {fields}")

fns = {("thalamus", "gpi_motor"): (lambda t: a.gpi), ("thalamus", "cerebellar_motor"): (lambda t: a.deep),
       ("motor_cortex", "feedforward"): (lambda t: a.ff)}
opts = {"thalamus": {"arousal": a.arousal}} if a.arousal is not None else None
mods = ["thalamus", "motor_cortex"] + [m for m in a.extra_modules.split(",") if m]
b = Brain(modules=mods, sides=("L",), tstop=a.tstop, threads=a.threads, seed=a.seed, verbose=False,
          stand_in_rate_fns=fns, build_opts=opts)
done = list(pre_done)
for spec in a.stim_rate:
    lb, f = spec.rsplit("=", 1)
    n_ = 0
    for r in b.regions.values():
        for nc in r.ncs.get(lb, []):
            st = nc.pre()
            if st is not None and st.hname().startswith("NetStim"):
                st.interval = st.interval / float(f); n_ += 1
    if not n_:
        raise SystemExit(f"--stim-rate {spec}: no NetStims matched")
    done.append(f"{lb} rate x{f} ({n_})")
for spec in a.scale:
    lhs, f = spec.rsplit("=", 1)
    parts = lhs.split("|")
    label, pre, post = parts[0], (parts[1] if len(parts) > 1 else None), (parts[2] if len(parts) > 2 else None)
    n = 0
    for r in b.regions.values():
        lst = r.ncs.get(label)
        if not lst:
            continue
        meta = r.nc_meta.get(label)
        for q, nc in enumerate(lst):
            if (pre or post) and meta:
                if (pre and meta[q][0].name != pre) or (post and meta[q][2].name != post):
                    continue
            nc.weight[0] *= float(f)
            n += 1
    if n == 0:
        raise SystemExit(f"--scale {spec}: no NetCons matched")
    done.append(f"{lhs} x{f} ({n})")
from brain.regions.base import Region  # noqa: E402
for g in a.gen:
    mod_, port_, n_, rate_ = g.split(":")
    r_ = b.region("L", mod_)
    srcs = [r_.spike_source(Region.poisson_times(b.rng, float(rate_), 0, a.tstop)) for _ in range(int(n_))]
    r_.feed(port_, srcs)
    done.append(f"generated {port_} {n_} x {rate_} Hz")
print("options: " + ("; ".join(done) or "none") + (f"; arousal {a.arousal}" if a.arousal is not None else ""), flush=True)
b.run(a.tstop, show=False)
th, mc = b.region("L", "thalamus"), b.region("L", "motor_cortex")
rel, l5 = th.pops["motor_relay"], mc.pops["l5"]
t0, t1 = 500.0, a.tstop


def trace(pop, bin_):
    e, r = pop.rate_trace(t0, t1, bin_)
    return np.asarray(r, dtype=float)


def cv(x):
    return float(np.std(x) / max(np.mean(x), 1e-9))


r50, l50 = trace(rel, 50.0), trace(l5, 50.0)
r400 = trace(rel, 400.0)
rr = float(np.mean(rel.rates(t0, t1)))
r5 = trace(rel, 5.0)
r5 = r5 - r5.mean()
ps = np.abs(np.fft.rfft(r5)) ** 2
fq = np.fft.rfftfreq(len(r5), 0.005)
band = (fq >= 2) & (fq <= 60)
pk = float(fq[band][np.argmax(ps[band])])
out = dict(name=a.name, modules=mods, options="; ".join(done) or "none", arousal=a.arousal, relay=rr, l5=float(np.mean(l5.rates(t0, t1))),
           reticular=float(np.mean(th.pops["reticular"].rates(t0, t1))), l23=float(np.mean(mc.pops["l23"].rates(t0, t1))),
           l6=float(np.mean(mc.pops["l6"].rates(t0, t1))),
           cv50=cv(r50), cv50_count=float(1 / np.sqrt(max(rel.n * rr * 0.05, 1e-9))),
           cv400=cv(r400), cv400_count=float(1 / np.sqrt(max(rel.n * rr * 0.4, 1e-9))),
           corr_relay_l5=float(np.corrcoef(r50, l50)[0, 1]), peak_hz=pk, relay_cells=rel.n, dt=CONFIG["simulation"]["dt"],
           wall=float(getattr(b, "wall", 0.0)))
# the relay's inputs: their own 400 ms CV and their correlation with the relay at 50 ms
for key, (side, mod_, pop_) in {"gpi": ("L", "basal_ganglia", "gpi"), "deep": ("L", "cerebellum", "deep_nuclear"),
                                "pontine": ("M", "brainstem", "pontine"), "reticular_": ("L", "thalamus", "reticular"),
                                "purkinje": ("L", "cerebellum", "purkinje")}.items():
    rg = b.region(side, mod_)
    if rg is None or pop_ not in rg.pops:
        continue
    x50, x400 = trace(rg.pops[pop_], 50.0), trace(rg.pops[pop_], 400.0)
    out[f"{key}_cv400"] = cv(x400)
    out[f"{key}_rate"] = float(np.mean(rg.pops[pop_].rates(t0, t1)))
    x5 = trace(rg.pops[pop_], 5.0)
    cnt5 = 1 / np.sqrt(max(rg.pops[pop_].n * out[f"{key}_rate"] * 0.005, 1e-9))
    out[f"{key}_sync"] = cv(x5) / cnt5          # CV of the population count in 5 ms bins / its counting value (1 = independent)
    out[f"{key}_n"] = rg.pops[pop_].n
    out[f"{key}_r_relay"] = float(np.corrcoef(x50, r50)[0, 1])
print("N9 " + json.dumps(out), flush=True)
