"""
Sensory cortex alone, driven like the task drives it (PLAN step A): how
much of the stimulus survives to layer 5, column by column.

    python brain/probe_sensory.py                          # the brain's sensory cortex as it is
    python brain/probe_sensory.py --g-surround 1           # with surround inhibition between columns
    python brain/probe_sensory.py --sweep 0,0.5,1,2,4      # one process per value, then a table

The area is built as the assembled brain builds it (cortex.build,
generated=False, g_col 1.6) and its ports are wired from generated trains:
- "thalamus": three relay patches of 40 trains (the sensory relay at scale
  1), topographic (patch i -> column i of L4, L5, L6 and baskets; weight
  x0.35 as connectome.py); stimulus patch 75 Hz from stimulus onset to the
  end of the response window, the other stimulus patch 10 Hz, the go-cue
  patch 2.6 Hz between cues and 67 Hz during the 400 ms go cue (rates
  measured in the full brain);
- "feedback": association L2/3 at 5 Hz onto the apical tufts (x0.25).
Trial timing from world.Task (no delay; ITI 600 ms), stimuli A / B
alternating pseudo-randomly. Reported, mean over presentations: L5 and
L2/3 rate per column during the stimulus (t0 .. go cue) and the response
window, the stimulus-column / other-column ratio, resting rates (300 ms
before each stimulus), and leave-one-out decoding of the stimulus from
column-pooled L2/3 rates in the first 300 ms (as run_task.py).
Writes brain/results/probe_sensory_<name>.txt and .json.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(HERE)

# The scale is set here, before any brain module reads config.json: --scale (default 1.0), never the environment
# alone, so a missing BRAIN_SCALE cannot put a run at 4.363 (review 15 Nov 2026). Child processes get --scale too.
_sc = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--scale" or x.startswith("--scale=")), None)
os.environ["BRAIN_SCALE"] = str(float(_sc or 1.0))

import numpy as np  # noqa: E402

RES = os.path.join(HERE, "results")
RELAY = {"stim": 75.0, "other": 10.0, "go_rest": 2.6, "go_cue": 67.0}
FEEDBACK_HZ = 5.0
N_PATCH = 40


def decode(X, y):
    hits = 0
    for i in range(len(y)):
        m = np.arange(len(y)) != i
        cents = {s: X[m][y[m] == s].mean(axis=0) for s in set(y[m])}
        hits += min(cents, key=lambda s: np.linalg.norm(X[i] - cents[s])) == y[i]
    return 100.0 * hits / len(y)


def session(a):
    from brain.regions import cortex
    from brain.regions.base import CONFIG, Region
    from brain.world import Task
    from brain import connectome
    task = Task(n_trials=a.n, delay=0.0, seed=a.seed)
    tstop = task.tstop
    r = cortex.build("sensory_cortex", threads=a.threads, seed=a.seed, tstop=tstop, generated=False, g_col=a.g_col,
                     g_surround=a.g_surround, surround_from=tuple(a.surround_from.split(",")),
                     surround_mode=a.surround_mode)
    rng = np.random.default_rng(a.seed + 7000)

    def patch_fn(p):
        ev = []
        for tr in task.trials:
            if p == 2:
                ev.append((tr.t_go, tr.t_go + 400.0, RELAY["go_cue"]))
            elif (tr.stimulus == "A") == (p == 0):
                ev.append((tr.t0, tr.t_resp_end, RELAY["stim"]))
        rest = RELAY["go_rest"] if p == 2 else RELAY["other"]

        def f(t):
            for x0, x1, v in ev:
                if x0 <= t < x1:
                    return v
            return rest
        return f

    th_scale = next(p.scale for p in connectome.PATHWAYS if p.dst_region == "sensory_cortex" and p.dst_port == "thalamus")
    fb_scale = next(p.scale for p in connectome.PATHWAYS if p.dst_region == "sensory_cortex" and p.dst_port == "feedback")
    for p in range(3):
        if p == 2 and a.no_go_patch:
            continue                     # no t2 -> t2 thalamocortical pathway: the go cue does not drive a column
        src = [r.spike_source(Region.modulated_times(rng, patch_fn(p), 0, tstop)) for _ in range(N_PATCH)]
        for s in r.ports["thalamus"]:
            post_idx = np.array_split(np.arange(s["post"].n), 3)[p]
            r.drive(s["post"], src, w=s["w"] * th_scale, kind=s["kind"], target=s["target"], k=s["k"],
                    delay=2.0, label=s["label"], post_idx=post_idx)
    n_assoc = int(round(CONFIG["association_cortex"]["l23"] * CONFIG.get("scale", 1.0)))
    fb = [r.spike_source(Region.poisson_times(rng, FEEDBACK_HZ, 0, tstop)) for _ in range(n_assoc)]
    for s in r.ports["feedback"]:
        r.drive(s["post"], fb, w=s["w"] * fb_scale, kind=s["kind"], target=s["target"], k=s["k"],
                delay=s["delay"], label=s["label"])

    t_wall = time.time()
    r.run(tstop, show=False)
    cols = {k: np.array_split(np.arange(r.layers[k].n), 3) for k in ("l23", "l5")}
    out = {k: {"stim": [], "resp": [], "rest": []} for k in ("l23", "l5")}
    X, y = [], []
    for tr in task.trials:
        for k in ("l23", "l5"):
            p = r.layers[k]
            for key, (t0, t1) in (("stim", (tr.t0, tr.t_go)), ("resp", (tr.t_go, tr.t_resp_end)),
                                  ("rest", (tr.t0 - 300.0, tr.t0))):
                rt = p.rates(t0, t1)
                c = [float(rt[cc].mean()) for cc in cols[k]]
                if tr.stimulus == "B":           # report as (stimulus column, other stimulus column, go column)
                    c = [c[1], c[0], c[2]]
                out[k][key].append(c)
        rt = r.layers["l23"].rates(tr.t0, tr.t0 + 300.0)
        X.append([rt[cc].mean() for cc in cols["l23"]])
        y.append(tr.stimulus)
    res = dict(no_go_patch=a.no_go_patch, g_surround=a.g_surround, surround_from=a.surround_from, surround_mode=a.surround_mode, g_col=a.g_col, seed=a.seed, n=a.n,
               wall=time.time() - t_wall, decode=decode(np.array(X), np.array(y)))
    for k in ("l23", "l5"):
        for key in ("stim", "resp", "rest"):
            v = np.array(out[k][key])
            res[f"{k}_{key}"] = v.mean(axis=0).tolist()
            res[f"{k}_{key}_sem"] = (v.std(axis=0) / np.sqrt(len(v))).tolist()
    # time course from stimulus onset, 100 ms bins (stimulus column / other / go column, and baskets)
    bins = np.arange(-200.0, 900.0, 100.0)
    prof = {k: np.zeros((len(bins), 3)) for k in ("l23", "l5")}
    prof_b = np.zeros(len(bins))
    for tr in task.trials:
        for bi, b0 in enumerate(bins):
            for k in ("l23", "l5"):
                rt = r.layers[k].rates(tr.t0 + b0, tr.t0 + b0 + 100.0)
                c = [rt[cc].mean() for cc in cols[k]]
                if tr.stimulus == "B":
                    c = [c[1], c[0], c[2]]
                prof[k][bi] += np.array(c) / len(task.trials)
            prof_b[bi] += r.pops["basket"].rates(tr.t0 + b0, tr.t0 + b0 + 100.0).mean() / len(task.trials)
    res["profile_bins"] = bins.tolist()
    res["profile"] = {k: v.tolist() for k, v in prof.items()}
    res["profile_basket"] = prof_b.tolist()
    basket = r.pops["basket"]
    res["basket_rest"] = float(np.mean([basket.rates(tr.t0 - 300.0, tr.t0).mean() for tr in task.trials]))
    res["basket_stim"] = float(np.mean([basket.rates(tr.t0, tr.t_go).mean() for tr in task.trials]))
    lines = [f"probe_sensory  {time.strftime('%Y-%m-%d %H:%M')}  {'no go patch  ' if a.no_go_patch else ''}g_surround {a.g_surround:g} (from {a.surround_from}, "
             f"mode {a.surround_mode})  "
             f"g_col {a.g_col:g}  seed {a.seed}  {a.n} presentations",
             f"relay (Hz) {json.dumps(RELAY)}; feedback {FEEDBACK_HZ:g} Hz",
             "rates (Hz, mean over presentations): stimulus column / other stimulus column / go column"]
    for k in ("l5", "l23"):
        for key, name in (("stim", "stimulus"), ("resp", "response"), ("rest", "rest")):
            v = res[f"{k}_{key}"]
            ratio = v[0] / max(v[1], 1e-6)
            lines.append(f"  {k:<4} {name:<9} {v[0]:5.1f} / {v[1]:5.1f} / {v[2]:5.1f}   ratio {ratio:.2f}")
    lines.append(f"  basket rest {res['basket_rest']:.1f} Hz, during stimulus {res['basket_stim']:.1f} Hz")
    lines.append("  time course from stimulus onset (go cue at 300 ms, response to 700): ms  L5 stim/other/go  L2/3 stim/other/go  basket")
    for bi, b0 in enumerate(bins):
        l5, l23 = prof["l5"][bi], prof["l23"][bi]
        lines.append(f"    {b0:5.0f}  {l5[0]:5.1f} {l5[1]:5.1f} {l5[2]:5.1f}   {l23[0]:5.1f} {l23[1]:5.1f} {l23[2]:5.1f}   {prof_b[bi]:5.1f}")
    lines.append(f"  stimulus decodable from L2/3 (leave-one-out, column-pooled): {res['decode']:.0f}%")
    lines.append(f"  wall {res['wall']:.0f} s")
    print("\n".join(lines), flush=True)
    name = a.name or f"g{a.g_surround:g}"
    with open(os.path.join(RES, f"probe_sensory_{name}.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(RES, f"probe_sensory_{name}.json"), "w") as f:
        json.dump(res, f)
    return res


def sweep(a):
    vals = [float(x) for x in a.sweep.split(",")]
    tag = a.tag
    procs = []
    for v in vals:
        name = f"sweep{tag}_g{v:g}"
        cmd = [sys.executable, os.path.abspath(__file__), "--scale", os.environ["BRAIN_SCALE"], "--g-surround", str(v), "--surround-from", a.surround_from,
               "--g-col", str(a.g_col), "--seed", str(a.seed), "--n", str(a.n), "--threads", str(a.threads or 1),
               "--name", name]
        log = open(os.path.join(RES, f"probe_sensory_{name}.log"), "w")
        procs.append((v, name, subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT), log))
    for v, name, p, log in procs:
        p.wait()
        log.close()
    lines = [f"surround sweep  {time.strftime('%Y-%m-%d %H:%M')}  from {a.surround_from}  g_col {a.g_col:g}  seed {a.seed}  "
             f"{a.n} presentations",
             f"{'g_surround':>10}  {'L5 stim/other (stimulus)':>26}  {'ratio':>5}  {'L5 response':>14}  {'ratio':>5}  "
             f"{'L5 rest':>7}  {'L2/3 stim/other':>16}  {'L2/3 rest':>9}  decode"]
    for v, name, p, log in procs:
        try:
            r = json.load(open(os.path.join(RES, f"probe_sensory_{name}.json")))
        except FileNotFoundError:
            lines.append(f"{v:>10g}  FAILED (see results/probe_sensory_{name}.log)")
            continue
        s5, p5, r5, s3, r3 = r["l5_stim"], r["l5_resp"], r["l5_rest"], r["l23_stim"], r["l23_rest"]
        lines.append(f"{v:>10g}  {s5[0]:>12.1f} / {s5[1]:<11.1f}  {s5[0] / max(s5[1], 1e-6):5.2f}  "
                     f"{p5[0]:>6.1f} / {p5[1]:<5.1f}  {p5[0] / max(p5[1], 1e-6):5.2f}  {np.mean(r5):7.1f}  "
                     f"{s3[0]:>7.1f} / {s3[1]:<6.1f}  {np.mean(r3):9.1f}  {r['decode']:4.0f}%")
    print("\n".join(lines))
    with open(os.path.join(RES, f"probe_sensory_sweep{tag}.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0, help="model scale (1.0 = ~11k cells; 4.363 = 50k)")
    ap.add_argument("--g-surround", type=float, default=0.0)
    ap.add_argument("--surround-from", default="l23", help="layers whose pyramids drive the other columns' baskets")
    ap.add_argument("--surround-mode", default="add", choices=["add", "own"],
                    help="add: extra own-column inhibition; own: existing basket output re-aimed at its own column")
    ap.add_argument("--no-go-patch", action="store_true", help="drop the go-cue relay patch -> third column input")
    ap.add_argument("--g-col", type=float, default=1.6, help="within-column L2/3 -> L5 gain (the brain uses 1.6)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=24, help="stimulus presentations")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--sweep", default=None, help="comma-separated g_surround values, one process each")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    from brain import connectome
    if not any(p.dst_region == "sensory_cortex" and p.dst_port == "thalamus" and p.pre == "t2" for p in connectome.PATHWAYS):
        a.no_go_patch = True         # the model has no t2 -> t2 pathway (15 Nov 2026): the probe follows it
    if a.sweep:
        sweep(a)
    else:
        session(a)


if __name__ == "__main__":
    main()
