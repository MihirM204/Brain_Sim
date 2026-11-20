"""Probe: how strong is the striatal decision in the full brain?

Builds the one-sided full brain, runs a few trials with no learning and
prints, per trial, the activity at each stage of the choice during the
response window: striatal fast-spiking interneurons, D1 cells of the two
motor channels, their GPi output, the motor relay halves and the motor
cortex halves. Options let you try a change without editing the model.

    python brain/probe_decision.py                       # current settings
    python brain/probe_decision.py --fs-w 0.0004         # weaker cortex -> FS input
    python brain/probe_decision.py --lateral 1.5 --ts 0.006
    python brain/probe_decision.py --learned             # impose the weights the 60-trial run learned

Run from the repo root with the venv active (about 3 min per trial on the Mac).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.chdir(HERE)                      # the compiled mechanisms load from here

# The scale is set here, before any brain module reads config.json: --scale (default 1.0), never the environment
# alone, so a missing BRAIN_SCALE cannot put a run at 4.363 (review 15 Nov 2026). Child processes get --scale too.
_sc = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--scale" or x.startswith("--scale=")), None)
os.environ["BRAIN_SCALE"] = str(float(_sc or 1.0))

_dt = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--dt" or x.startswith("--dt=")), None)
if _dt:
    os.environ["BRAIN_DT"] = str(float(_dt))

import numpy as np

from brain import connectome
from brain.assembly import Brain
from brain.regions import basal_ganglia as bgm
from brain.world import Task
import brain.run_task as rt

ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.0, help="model scale (1.0 = ~11k cells; 4.363 = 50k)")
ap.add_argument("--dt", type=float, default=None, help="time step, ms (default config.json 0.025)")
ap.add_argument("--early8", action="store_true", help="stop after 8 trials if 5 or more had no action (review 17 Nov 21:10)")
ap.add_argument("--trials", type=int, default=4)
ap.add_argument("--seed", type=int, default=4)
ap.add_argument("--threads", type=int, default=None)
ap.add_argument("--fs-w", type=float, default=None, help="cortex -> striatal FS weight (model: 0.001)")
ap.add_argument("--lateral", type=float, default=1.0, help="D1 -> D1 between-channel inhibition factor")
ap.add_argument("--ts", type=float, default=None, help="thalamostriatal (go cue) weight onto D1 (model: 0.006)")
ap.add_argument("--parallel-loops", action="store_true", help="basal_ganglia.PARALLEL_LOOPS: D1 -> D1 inhibition only "
                "between the two action channels; prefrontal L5 -> channel 1 only (review 17 Nov 2026, 18:20)")
ap.add_argument("--go-scale", type=float, default=None, help="basal_ganglia.TS_SCALE, the go-cue weight factor (model 0.2)")
ap.add_argument("--tc", type=float, default=None, help="motor relay -> motor cortex scale (model: 2.0)")
ap.add_argument("--ctx-scale", type=float, default=None, help="cortex -> striatum pathway scale (model: 1.0)")
ap.add_argument("--sens-scale", type=float, default=None, help="sensory cortex L5 -> striatum pathway scale (model: 1.0)")
ap.add_argument("--sens-share", type=float, default=None,
                help="sensory L5 -> striatum part of each MSN's fixed cortical fan-in, relative to the other pathways (model: 1.0)")
ap.add_argument("--sens-cols", action="store_true",
                help="sensory L5 -> striatum from the stimulus columns (A, B) only, not the go-cue column")
ap.add_argument("--d2-w", type=float, default=None, help="factor on the cortex -> D2 weight (model: 1.0)")
ap.add_argument("--learned", type=float, default=0.0,
                help="impose the sensory L5 -> D1/D2 weights (w/w0) learned in the 120-trial run of 11 Nov 2026, "
                     "scaled by this factor (1 = as learned, 0 = naive)")
ap.add_argument("--bias", type=float, default=0.0,
                help="extra fraction on the go-cue (thalamostriatal) weight onto channel-1 D1 cells only: "
                     "how large a channel bias the striatal race needs before it follows it")
ap.add_argument("--relay-drive", action="store_true", help="N3 readout (review 18 Nov 23:25): per motor relay half and per "
                "motor L5 half (winner / other): rate, burst fraction, drive by source, acted vs no-action trials")
ap.add_argument("--compete", type=float, default=None, help="N3e / N3f probe: motor cortex g_compete (model 2.0)")
ap.add_argument("--surround3", type=float, default=None, help="N12 k1 / review 20 Nov 12:15: g_surround for association, "
                "prefrontal and motor cortex (sensory cortex has 4.0 in AREA_OPTS; its g_col 8 is not added)")
ap.add_argument("--gpi-relay", type=float, default=None, help="P1 probe: scale factor on the GPi -> motor relay pathway (model 1.0)")
ap.add_argument("--cb-relay", type=float, default=None, help="N3d probe: scale of the cerebellar deep nuclei -> motor relay "
                "pathway (model 1.0)")
ap.add_argument("--d1gpi", type=float, default=None, help="N3b probe: factor on the D1 -> GPi (direct pathway) weights")
ap.add_argument("--brain-seed", type=int, default=None, help="seed of the brain's build (wiring); default config.json's "
                "(--seed only sets the task). Use the learning run's --seed with --load-ckpt")
ap.add_argument("--load-ckpt", default=None, help="impose the learned cortex -> MSN weights of a run_task checkpoint "
                "(e.g. brain/results/ckpt/sd_full_tc1.npz); use the run's --seed so the wiring matches (checked)")
ap.add_argument("--small", action="store_true", help="brainstem+thalamus+basal ganglia+motor cortex only")
ap.add_argument("--modules", default="full", help="full (one-sided brain) or reduced (brainstem, thalamus, BG, sensory "
                "and motor cortex: the S-B loop)")
ap.add_argument("--record", default=None, help="save the spike trains of every striatal input (motor, prefrontal, "
                "association, sensory L5, sensory relay) and the trial schedule here (.npz), for bench_striatum.py --replay")
a = ap.parse_args()

if a.ts is not None:
    bgm.TS_W = (a.ts, bgm.TS_W[1], bgm.TS_W[2])
if a.parallel_loops:
    bgm.PARALLEL_LOOPS = True
if a.go_scale is not None:
    bgm.TS_SCALE = a.go_scale
print(f"model: parallel loops {bgm.PARALLEL_LOOPS}, go cue x{bgm.TS_SCALE}, cortex->MSN x{bgm.CTX_MSN_SCALE}, "
      f"LAT_W {bgm.LAT_W}", flush=True)
if a.gpi_relay is not None:
    connectome.PATHWAYS = [p._replace(scale=p.scale * a.gpi_relay) if (p.src_pop == "gpi" and p.dst_port == "gpi_motor")
                           else p for p in connectome.PATHWAYS]
    print(f"GPi -> motor relay scale x{a.gpi_relay} (probe option; model unchanged)", flush=True)
if a.cb_relay is not None:
    connectome.PATHWAYS = [p._replace(scale=p.scale * a.cb_relay) if (p.src_pop == "deep_nuclear" and p.dst_port == "cerebellar_motor")
                           else p for p in connectome.PATHWAYS]
    print(f"cerebellar deep nuclei -> motor relay scale x{a.cb_relay} (probe option; model unchanged)", flush=True)
if a.tc is not None:
    connectome.PATHWAYS = [p._replace(scale=a.tc) if (p.src_pop == "motor_relay" and p.dst_region == "motor_cortex") else p
                           for p in connectome.PATHWAYS]
if a.ctx_scale is not None:
    connectome.PATHWAYS = [p._replace(scale=a.ctx_scale) if (p.dst_region == "basal_ganglia" and p.dst_port == "cortex") else p
                           for p in connectome.PATHWAYS]
if a.sens_scale is not None:
    connectome.PATHWAYS = [p._replace(scale=a.sens_scale) if (p.src_region == "sensory_cortex" and p.dst_region == "basal_ganglia"
                                                           and p.dst_port == "cortex") else p
                           for p in connectome.PATHWAYS]
if a.sens_share is not None:
    connectome.PATHWAYS = [p._replace(share=a.sens_share) if (p.src_region == "sensory_cortex" and p.dst_region == "basal_ganglia"
                                                           and p.dst_port == "cortex") else p
                           for p in connectome.PATHWAYS]
if a.sens_cols:     # each sensory pathway -> two, from column A (t0) and column B (t1), half the share each
    new = []
    for p in connectome.PATHWAYS:
        if p.src_region == "sensory_cortex" and p.dst_region == "basal_ganglia" and p.dst_port == "cortex":
            new += [p._replace(pre="t0", share=p.share / 2), p._replace(pre="t1", share=p.share / 2)]
        else:
            new.append(p)
    connectome.PATHWAYS = new
opts = {"basal_ganglia": {"lateral": a.lateral}}
if a.compete is not None:
    opts["motor_cortex"] = {"g_compete": a.compete}
    print(f"motor cortex g_compete {a.compete} (probe option; model 2.0)", flush=True)
if a.surround3 is not None:
    for m_ in ("association_cortex", "prefrontal_cortex", "motor_cortex"):
        opts.setdefault(m_, {})["g_surround"] = a.surround3
    print(f"g_surround {a.surround3} in association, prefrontal and motor cortex (probe option; model unchanged)", flush=True)
if a.fs_w is not None:
    opts["basal_ganglia"]["fs_cortex_w"] = a.fs_w
if a.d2_w is not None:
    opts["basal_ganglia"]["d2_cortex"] = a.d2_w

stimuli = "".join("AB"[i % 2] for i in range(a.trials))
task = Task(n_trials=a.trials, delay=0.0, seed=a.seed, stimuli=stimuli)
modules = (["brainstem", "thalamus", "basal_ganglia", "motor_cortex"] if a.small else
           rt.MODULES_REDUCED if a.modules == "reduced" else rt.MODULES_ONE_SIDE)
b = Brain(modules=modules, sides=("L",), tstop=task.tstop, threads=a.threads, seed=a.brain_seed,
          sensory_trains=task.sensory_trains(), sensory_groups=task.sensory_groups(), verbose=False, build_opts=opts)
LEARNED = {   # (stimulus column, channel 0 = action 1 / 1 = action 2, d1|d2): w/w0 after the
              # 120-trial phasic-cue run (task_learn_delay0_phasic120, 11 Nov 2026)
    (0, 0, "d1"): 1.37, (0, 0, "d2"): 0.82, (0, 1, "d1"): 0.59, (0, 1, "d2"): 0.85,
    (1, 0, "d1"): 0.80, (1, 0, "d2"): 0.76, (1, 1, "d1"): 1.82, (1, 1, "d2"): 0.65}
if a.learned and not a.small:
    from brain.plasticity import CorticostriatalLearning
    lr = CorticostriatalLearning(b, side="L")
    l5s = b.region("L", "sensory_cortex").pops["l5"]
    cols = np.array_split(np.arange(l5s.n), 3)
    chans = b.region("L", "basal_ganglia").channels
    n_set = 0
    for (gi, ci, name), f in LEARNED.items():
        post = chans[(0, 2)[ci]]["msn_" + name]
        m = (lr.pre_key == id(l5s)) & np.isin(lr.pre_idx, cols[gi]) & (lr.sign == (1.0 if name == "d1" else -1.0)) \
            & np.isin(lr.post_idx, post)
        for i in np.where(m)[0]:
            lr.ncs[i].weight[0] = lr.w0[i] * (1.0 + a.learned * (f - 1.0))
        n_set += int(m.sum())
    print(f"learned weights imposed (x{a.learned}) on {n_set} sensory L5 -> striatum synapses")
if a.load_ckpt:
    from brain.plasticity import CorticostriatalLearning
    lr_ = CorticostriatalLearning(b, side="L")
    ck_ = np.load(a.load_ckpt if os.path.isabs(a.load_ckpt) else os.path.join(os.path.dirname(HERE), a.load_ckpt))
    if len(ck_["w"]) != lr_.n or not np.allclose(ck_["base"], lr_.w0, rtol=1e-9, atol=0):
        raise SystemExit(f"--load-ckpt: the checkpoint's synapses ({len(ck_['w'])}) do not match this build ({lr_.n}) "
                         "or their starting weights differ: use the run's --seed and modules")
    for nc_, w_ in zip(lr_.ncs, ck_["w"]):
        nc_.weight[0] = float(w_)
    print(f"learned weights loaded from {a.load_ckpt} (after trial {int(ck_['k'])}) on {lr_.n} synapses; no learning", flush=True)
if a.d1gpi:
    bgd = b.region("L", "basal_ganglia")
    n_d = 0
    for nc_ in bgd.ncs.get("d1->gpi (direct)", []):
        nc_.weight[0] *= a.d1gpi
        n_d += 1
    print(f"D1 -> GPi (direct) weights x{a.d1gpi} on {n_d} synapses (probe option; model unchanged)", flush=True)
if a.bias:
    bg0 = b.region("L", "basal_ganglia")
    ch1 = set(np.asarray(bg0.channels[0]["msn_d1"]).tolist())
    n_b = 0
    for label, lst in bg0.ncs.items():
        meta = bg0.nc_meta.get(label)
        if "thalamostriatal" not in label or not meta or len(meta) != len(lst):
            continue
        for nc, m in zip(lst, meta):
            if m[2] is bg0.pops["msn_d1"] and m[3] in ch1:
                nc.weight[0] *= 1.0 + a.bias
                n_b += 1
    print(f"channel-1 bias x{1 + a.bias:.2f} on {n_b} go-cue -> D1 synapses")
if a.early8 and len(task.trials) > 8:
    b.run(task.trials[7].t_end, show=True)
    n_none8 = sum(1 for tr in task.trials[:8] if task.read_action(b, tr) == 0)
    if n_none8 >= 5:
        print(f"early stop: {n_none8} of the first 8 trials had no action", flush=True)
        task.trials = task.trials[:8]
        task.tstop = task.trials[-1].t_end
    else:
        print(f"first 8 trials: {n_none8} without an action; continuing", flush=True)
        b.run(task.tstop, show=True, t_start=True)
else:
    b.run(task.tstop, show=True)
from brain.regions.base import CONFIG as _CFG
print(f"time step {_CFG['simulation']['dt']} ms", flush=True)
if a.record:          # the brain's striatal input, for the bench's replay mode (review 16 Nov 2026, 15:35)
    rec = {"trials": np.array([(tr.t0, tr.t_end) for tr in task.trials]), "stimuli": np.array([tr.stimulus for tr in task.trials]), "tstop": task.tstop,
           "scale": float(os.environ["BRAIN_SCALE"]), "modules": np.array(modules)}
    for m_, p_ in (("motor_cortex", "l5"), ("prefrontal_cortex", "l5"), ("association_cortex", "l5"),
                   ("sensory_cortex", "l5"), ("thalamus", "sensory_relay")):
        r_ = b.region("L", m_)
        if r_ is None:
            continue
        t_, i_ = r_.pops[p_].spikes(0.0, task.tstop)
        rec[f"{m_}.{p_}|t"], rec[f"{m_}.{p_}|i"], rec[f"{m_}.{p_}|n"] = np.asarray(t_), np.asarray(i_, int), r_.pops[p_].n
    out_ = a.record if os.path.isabs(a.record) else os.path.join(os.path.dirname(HERE), a.record)   # from the repo root
    os.makedirs(os.path.dirname(out_) or '.', exist_ok=True)
    np.savez(out_, **rec)
    print(f"recorded the striatal inputs of {len(task.trials)} trials to {a.record}")
bg = b.region("L", "basal_ganglia")
fs, d1, d2 = bg.pops["striatal_fs"], bg.pops["msn_d1"], bg.pops["msn_d2"]
print(f"settings: fs_w {a.fs_w or 0.001} lateral {a.lateral} ts {bgm.TS_W[0]} tc {a.tc or 2.0} ctx {a.ctx_scale or 1.0} sens {a.sens_scale or 1.0} d2 {a.d2_w or 1.0} | "
      f"rest: FS {fs.rates(300, 900).mean():.1f} Hz, D1 {d1.rates(300, 900).mean():.2f}, D2 {d2.rates(300, 900).mean():.2f}")
da = b.modulators.get("dopamine")
if da is not None and da.trace:
    lv = np.array([x[2] for x in da.trace])
    print(f"dopamine level: mean {lv.mean():.2f}, min {lv.min():.2f}, max {lv.max():.2f}")
l5 = {m: b.region("L", m).pops["l5"].rates(300, 900).mean() for m in ("motor_cortex", "prefrontal_cortex", "association_cortex", "sensory_cortex")
      if b.region("L", m) is not None}
rel = b.region("L", "thalamus").pops["sensory_relay"]
go_patch = np.array_split(np.arange(rel.n), 3)[2]
gaps = [(tr.t_resp_end + 200.0, tr.t_end) for tr in task.trials]
gap_rate = np.mean([rel.rates(*g)[go_patch].mean() for g in gaps])
gap_d1 = np.mean([d1.rates(*g).mean() for g in gaps])
print(f"between cues: go-cue relay patch {gap_rate:.1f} Hz, D1 {gap_d1:.2f} Hz")
print("rest L5 rates (Hz): " + ", ".join(f"{m.split('_')[0]} {v:.1f}" for m, v in l5.items()))
for tr in task.trials:
    act = task.read_action(b, tr)
    d10, d12, g0, g2, m0, m1 = task.choice_trace(b, tr)
    n1w, n1g, n1r = task.nonmotor_trace(b, tr)
    r0, r1, _, _ = tr.rates
    w = (tr.t_go, tr.t_resp_end)
    cue = rel.rates(*w)[go_patch].mean()
    pre = d1.rates(tr.t_go - 300.0, tr.t_go).mean()
    print(f"  {tr.stimulus}: action {act}  go-cue relay {cue:.0f}  D1 before {pre:.1f}  FS {fs.rates(*w).mean():.1f}  D2 {d2.rates(*w).mean():.1f}  "
          f"{'correct' if act == tr.correct else 'wrong' if act else '-'}  D1 {d10:.0f}/{d12:.0f} (non-motor {n1w:.0f}, rest {n1r:.1f})  "
          f"GPi {g0:.0f}/{g2:.0f} (non-motor {n1g:.0f})  relay {m0:.1f}/{m1:.1f}  motor {r0:.1f}/{r1:.1f}")
print("a clean decision looks like: D1 35/2, GPi 15/60, relay 6/0.5, motor 6/4 (one channel wins at every stage)")

# ---- readout 1: how selective is sensory L5 for the stimulus? (rates per column, stimulus window)
if b.region("L", "sensory_cortex") is not None:
    l5s = b.region("L", "sensory_cortex").pops["l5"]
    cols = np.array_split(np.arange(l5s.n), 3)
    print("sensory L5 column rates (Hz) during the stimulus (t0..go) and the response (go..end); columns A / B / go:")
    for stim in "AB":
        trs = [tr for tr in task.trials if tr.stimulus == stim]
        for nm, win in (("stimulus", lambda tr: (tr.t0, tr.t_go)), ("response", lambda tr: (tr.t_go, tr.t_resp_end))):
            r = np.mean([[l5s.rates(*win(tr))[c].mean() for c in cols] for tr in trs], axis=0)
            print(f"  {stim} {nm:<8}: {r[0]:5.1f} / {r[1]:5.1f} / {r[2]:5.1f}   (A-B column contrast {r[0] - r[1]:+.1f})")

# ---- readout 2: input drive (sum of weight x presynaptic rate per cell) onto the D1 cells of
# channel 1 (ch0) and channel 2 (ch2) in the response window, by source pathway
ch = bg.channels
cell_sets = {0: np.asarray(ch[0]["msn_d1"]), 1: np.asarray(ch[2]["msn_d1"])}
paths = []
for label, lst in bg.ncs.items():
    meta = bg.nc_meta.get(label)
    if not meta or len(meta) != len(lst):
        continue
    keep = [k for k, m in enumerate(meta) if m[2] is d1]
    if not keep:
        continue
    pre_pops = [meta[k][0] for k in keep]
    paths.append((label, np.array([lst[k].weight[0] for k in keep]), pre_pops,
                  np.array([meta[k][1] for k in keep]), np.array([meta[k][3] for k in keep])))
if paths:
    def drive_table(win_fn, title):
        print(title)
        tot = {(s_, k): np.zeros(2) for s_ in "AB" for k in "EI"}
        for label, w, pre_pops, pre_idx, post_idx in paths:
            kind = "I" if pre_pops[0].kind == "I" else "E"
            out = {}
            for stim in "AB":
                vals = []
                for tr in (x for x in task.trials if x.stimulus == stim):
                    rates = {id(pp): np.asarray(pp.rates(*win_fn(tr))) for pp in pre_pops}
                    contrib = w * np.array([rates[id(pp)][i] for pp, i in zip(pre_pops, pre_idx)])
                    vals.append([contrib[np.isin(post_idx, cell_sets[c])].sum() / len(cell_sets[c]) for c in (0, 1)])
                out[stim] = np.mean(vals, axis=0)
                tot[(stim, kind)] += out[stim]
            if max(out["A"].max(), out["B"].max()) < 1e-4:
                continue
            print(f"  {kind} {label:<58} A {out['A'][0]:7.3f} / {out['A'][1]:7.3f}   B {out['B'][0]:7.3f} / {out['B'][1]:7.3f}")
        for k, nm in (("E", "excitatory total"), ("I", "inhibitory total")):
            ta, tb = tot[("A", k)], tot[("B", k)]
            print(f"  {k} {nm:<58} A {ta[0]:7.3f} / {ta[1]:7.3f}   B {tb[0]:7.3f} / {tb[1]:7.3f}"
                  f"   ch1-ch2: A {ta[0] - ta[1]:+.3f}, B {tb[0] - tb[1]:+.3f}")
        print("    (excitatory: correct = ch1-ch2 > 0 on A, < 0 on B)")
    drive_table(lambda tr: (tr.t_go, tr.t_go + 50.0),
                "drive onto D1 (sum of w x pre rate per cell, uS*Hz), channel 1 / channel 2, first 50 ms after the go cue (before the race settles):")
    drive_table(lambda tr: (tr.t_go, tr.t_resp_end), "same, whole response window (includes the winner's feedback):")


# ---- readout 3 (S-D preparation, review 16 Nov 2026): why is the brain's striatum active between trials?
# Rest window = the 300 ms before each stimulus. For D1 and D2 of the two action channels: drive by source
# (sum of w x pre rate per cell, uS*Hz), the sources' resting rates against the bench's inputs, and each
# source's synchrony (Fano factor of the wired population's spike count in 5 ms bins; 1 = Poisson, as in the bench).
BENCH_REST = {"motor_cortex.l5": 11.1, "prefrontal_cortex.l5": 7.4, "association_cortex.l5": 7.0,
              "sensory_cortex.l5": 5.16, "thalamus.sensory_relay": 0.0}   # bench RATES; sensory rest from the probe json
rest_wins = [(tr.t0 - 300.0, tr.t0) for tr in task.trials]
act_cells = {nm: np.concatenate([np.asarray(ch[c]["msn_" + nm]) for c in (0, 2)]) for nm in ("d1", "d2")}
act_set = {nm: set(v.tolist()) for nm, v in act_cells.items()}
print("\nrest (300 ms before each stimulus): drive onto action-channel MSNs by source (uS*Hz per cell);"
      " pre rate brain / bench (Hz); Fano 5 ms (1 = Poisson)")
for nm, pop in (("d1", d1), ("d2", d2)):
    rows, tot = [], {"E": 0.0, "I": 0.0}
    for label, lst in bg.ncs.items():
        meta = bg.nc_meta.get(label)
        if not meta or len(meta) != len(lst):
            continue
        keep = [k for k, m in enumerate(meta) if m[2] is pop and m[3] in act_set[nm]]
        if not keep:
            continue
        pre_pops = {id(meta[k][0]): meta[k][0] for k in keep}
        kind = "I" if next(iter(pre_pops.values())).kind == "I" else "E"
        rates = {pid: np.mean([np.asarray(pp.rates(*w_)) for w_ in rest_wins], axis=0) for pid, pp in pre_pops.items()}
        drive = sum(lst[k].weight[0] * rates[id(meta[k][0])][meta[k][1]] for k in keep) / len(act_cells[nm])
        tot[kind] += drive
        pp = next(iter(pre_pops.values()))
        pre_idx = np.unique([meta[k][1] for k in keep])
        r_pre = float(rates[id(pp)][pre_idx].mean())
        key = f"{pp.region.name[2:] if pp.region.name[:2] in ('L.', 'R.') else pp.region.name}.{pp.name}"
        fanos = []
        for w_ in rest_wins:
            t_, ids_ = pp.spikes(*w_)
            cnt, _ = np.histogram(np.asarray(t_)[np.isin(ids_, pre_idx)], np.arange(w_[0], w_[1] + 5.0, 5.0))
            if cnt.mean() > 0:
                fanos.append(cnt.var() / cnt.mean())
        bench = BENCH_REST.get(key)
        rows.append(f"  {nm} {kind} {label:<58} {drive:7.3f}   pre {r_pre:5.1f}" + (f" / {bench:4.1f}" if bench is not None else "       ")
                    + (f"   Fano {np.mean(fanos):5.2f}" if fanos else ""))
    print("\n".join(rows))
    print(f"  {nm} total: E {tot['E']:.3f}, I {tot['I']:.3f};  rest rate {np.mean([pop.rates(*w_)[act_cells[nm]].mean() for w_ in rest_wins]):.2f} Hz")

# ---- D1 -> D1 inhibition by SOURCE channel (review 17 Nov 2026, 18:20): onto each action channel, in the response
# window and at rest (uS*Hz per target cell; per Hz of the source channel it should be ~0.079 from the other action
# channel, and nothing from channel 1 once the loops are parallel)
lat_lbl = [k for k in bg.ncs if k.startswith("d1->d1")]
names = {0: "action 1", 1: "non-motor", 2: "action 2"}
print("\nD1 -> D1 inhibition onto each action channel, by source channel (uS*Hz per cell) [source D1 rate Hz]:")
for wname, wf in (("window", lambda tr: (tr.t_go, tr.t_resp_end)), ("rest", lambda tr: (tr.t0 - 300.0, tr.t0))):
    for tgt in (0, 2):
        tcells = set(np.asarray(ch[tgt]["msn_d1"]).tolist())
        parts = {}
        for src in (0, 1, 2):
            if src == tgt:
                continue
            scells = set(np.asarray(ch[src]["msn_d1"]).tolist())
            tot, rate = [], []
            for tr in task.trials:
                rr = np.asarray(d1.rates(*wf(tr)))
                v = 0.0
                for lb in lat_lbl:
                    for nc, m in zip(bg.ncs[lb], bg.nc_meta[lb]):
                        if m[3] in tcells and m[1] in scells:
                            v += nc.weight[0] * rr[m[1]]
                tot.append(v / len(tcells))
                rate.append(rr[list(scells)].mean())
            parts[src] = (np.mean(tot), np.mean(rate))
        print(f"  {wname:<6} onto {names[tgt]}: " + ", ".join(
            f"from {names[k]} {v[0]:.3f} [{v[1]:.1f} Hz; {v[0] / max(v[1], 1e-3):.3f} per Hz]" for k, v in parts.items()))

# ---- gate acceptance in the brain (review 16 Nov 2026): no action < 15%, premature 0, rest D1/D2 < 2 Hz,
# winner D1 >= 15 Hz in the response window
gpi = bg.pops["gpi"]
prem, none_, win = 0, 0, []
for tr in task.trials:
    g_pre, g_st = gpi.rates(tr.t0 - 300.0, tr.t0), gpi.rates(tr.t0, tr.t_go)
    prem += any(g_st[ch[c]["gpi"]].mean() < 0.6 * g_pre[ch[c]["gpi"]].mean() for c in (0, 2))
    none_ += tr.action == 0
    r1 = d1.rates(tr.t_go, tr.t_resp_end)
    win.append(max(r1[ch[c]["msn_d1"]].mean() for c in (0, 2)))
n_tr = len(task.trials)
rest_d1 = np.mean([d1.rates(*w_)[act_cells["d1"]].mean() for w_ in rest_wins])
rest_d2 = np.mean([d2.rates(*w_)[act_cells["d2"]].mean() for w_ in rest_wins])
crit = [("no action < 15%", 100.0 * none_ / n_tr < 15, f"{none_}/{n_tr}"), ("premature 0", prem == 0, f"{prem}"),
        ("rest D1 < 2 Hz", rest_d1 < 2, f"{rest_d1:.2f}"), ("rest D2 < 2 Hz", rest_d2 < 2, f"{rest_d2:.2f}"),
        ("winner D1 >= 15 Hz", np.mean(win) >= 15, f"{np.mean(win):.1f} (mean over trials)")]
# ---- does motor cortex follow the striatum? (review 16 Nov 2026, 21:30: tc 1.0 may weaken the motor readout)
# striatal winner = the channel with the higher D1 rate in the response window; motor follows when the action
# read from motor L5 (half ratio >= 1.15) is that channel's action. L5 ratio = winner-channel half / other half.
fol, ratios, n_act = 0, [], 0
for tr in task.trials:
    d10, d12, _, _, _, _ = task.choice_trace(b, tr)
    r0, r1, _, _ = tr.rates
    win_ch = 1 if d10 >= d12 else 2
    ratios.append((r0 if win_ch == 1 else r1) / max(r1 if win_ch == 1 else r0, 1e-3))
    if tr.action:
        n_act += 1
        fol += tr.action == win_ch
print(f"\nmotor readout: acted trials on which motor cortex followed the striatal winner {fol}/{n_act}"
      f" ({100.0 * fol / max(n_act, 1):.0f}%, >= 75% needed); L5 half ratio, striatal winner's half / other, in the "
      f"response window: mean {np.mean(ratios):.2f}, >= 1.15 on {sum(r_ >= 1.15 for r_ in ratios)}/{len(ratios)} trials")
print("\ngate acceptance in the brain: " + "; ".join(f"{n_} {v_} {'OK' if ok_ else 'OUT'}" for n_, ok_, v_ in crit)
      + ("  -> PASS" if all(c_[1] for c_ in crit) else "  -> FAIL"))


# ---- N3 (review 18 Nov 2026, 23:25): what drives the motor relay halves and the motor L5 halves?
if a.relay_drive:
    th_ = b.region("L", "thalamus")
    mc_ = b.region("L", "motor_cortex")
    rel_ = th_.pops["motor_relay"]
    l5_ = mc_.pops["l5"]
    rh = np.array_split(np.arange(rel_.n), 2)
    mh = np.array_split(np.arange(l5_.n), 2)

    def burst_frac(pop, idx, t0, t1, isi_max=6.0):     # as thalamus._burst_fraction (the sleep test's count), per half
        t, ids = pop.spikes(t0, t1)
        t, ids = np.asarray(t), np.asarray(ids)
        nb, n = 0, 0
        for i in idx:
            s_ = np.sort(t[ids == i])
            if len(s_) >= 2:
                d = np.diff(s_)
                nb += int(np.sum(d < isi_max)); n += len(d)
        return nb / n if n else float("nan")

    def drive_by_source(region, post_pop, halves, win):
        """{label: (drive onto half 0, half 1)} in uS*Hz per cell, sign by the source kind (I negative)."""
        out = {}
        rates_cache = {}
        for label, lst in region.ncs.items():
            meta = region.nc_meta.get(label)
            if not meta or len(meta) != len(lst):
                continue
            acc = np.zeros(2)
            hit = False
            for nc_, m in zip(lst, meta):
                if m[2] is not post_pop:
                    continue
                hit = True
                pp = m[0]
                if id(pp) not in rates_cache:
                    rates_cache[id(pp)] = np.asarray(pp.rates(*win))
                v = nc_.weight[0] * rates_cache[id(pp)][m[1]] * (-1.0 if getattr(pp, "kind", "E") == "I" else 1.0)
                acc[0 if m[3] in hset[0] else 1] += v
            if hit:
                out[label] = acc / np.array([len(halves[0]), len(halves[1])])
        return out

    rows = {"acted": [], "none": []}
    for tr in task.trials:
        d10, d12, _, _, _, _ = task.choice_trace(b, tr)
        wh = 0 if d10 >= d12 else 1                 # the striatal winner's half (channel 0 -> half 0, channel 2 -> half 1)
        w_ = (tr.t_go, tr.t_resp_end)
        hset = [set(rh[0].tolist()), set(rh[1].tolist())]
        rd = drive_by_source(th_, rel_, rh, w_)
        hset = [set(mh[0].tolist()), set(mh[1].tolist())]
        md = drive_by_source(mc_, l5_, mh, w_)
        rr = np.asarray(rel_.rates(*w_)); mr = np.asarray(l5_.rates(*w_))
        rows["none" if tr.action == 0 else "acted"].append(dict(
            rel=(rr[rh[wh]].mean(), rr[rh[1 - wh]].mean()), mot=(mr[mh[wh]].mean(), mr[mh[1 - wh]].mean()),
            burst=(burst_frac(rel_, rh[wh], *w_), burst_frac(rel_, rh[1 - wh], *w_)),
            rd={k: (v[wh], v[1 - wh]) for k, v in rd.items()}, md={k: (v[wh], v[1 - wh]) for k, v in md.items()}))
    print("\nN3 readout, response window, winner half / other half (winner = the striatal winner's channel); "
          "drive in uS*Hz per cell, inhibitory negative; bursts = fraction of ISIs < 6 ms:")
    for kind, rs in rows.items():
        if not rs:
            continue
        mean2 = lambda f: tuple(np.nanmean([f(r_)[j] for r_ in rs]) for j in (0, 1))
        print(f"  {kind} trials ({len(rs)}): relay {mean2(lambda r_: r_['rel'])[0]:.2f} / {mean2(lambda r_: r_['rel'])[1]:.2f} Hz, "
              f"bursts {mean2(lambda r_: r_['burst'])[0]:.2f} / {mean2(lambda r_: r_['burst'])[1]:.2f}; "
              f"motor L5 {mean2(lambda r_: r_['mot'])[0]:.2f} / {mean2(lambda r_: r_['mot'])[1]:.2f} Hz")
        for key, title in (("rd", "onto the motor relay halves"), ("md", "onto the motor L5 halves")):
            labels = sorted({k for r_ in rs for k in r_[key]})
            print(f"    drive {title}:")
            for lb in labels:
                v = mean2(lambda r_, lb=lb: r_[key].get(lb, (np.nan, np.nan)))
                if max(abs(v[0]), abs(v[1])) < 1e-4:
                    continue
                print(f"      {lb:<62} {v[0]:+8.3f} / {v[1]:+8.3f}")


# ---- rest rates and ranges (review 19 Nov 2026, 05:45: every read-out probe reports them)
_rw = [(tr.t0 - 300.0, tr.t0) for tr in task.trials]
_mr = lambda pop, idx=None: float(np.mean([(np.asarray(pop.rates(*w_)) if idx is None else np.asarray(pop.rates(*w_))[idx]).mean()
                                           for w_ in _rw]))
_act = lambda nm: np.concatenate([np.asarray(bg.channels[c][nm]) for c in (0, 2)])
print("rest (300 ms before each stimulus): motor L5 {:.2f}, motor relay {:.2f}, GPi (action channels) {:.2f}, "
      "D1 {:.2f}, D2 {:.2f} Hz".format(_mr(b.region("L", "motor_cortex").pops["l5"]), _mr(b.region("L", "thalamus").pops["motor_relay"]),
                                     _mr(bg.pops["gpi"], _act("gpi")), _mr(d1, _act("msn_d1")), _mr(d2, _act("msn_d2"))))
_hok, _hl = b.health_lines(500.0, task.tstop)
print("populations out of range: " + (", ".join(ln.split()[1] for ln in _hl if ln.strip().startswith("OUT")) or "none"))


# ---- N3e / N3f additions (review 19 Nov 2026, 15:05): splits at rest; wrong actions by cause
_l5 = b.region("L", "motor_cortex").pops["l5"]
_mh = np.array_split(np.arange(_l5.n), 2)
_splits = 0
for tr in task.trials:
    r_ = np.asarray(_l5.rates(tr.t0 - 400.0, tr.t0))
    x0, x1 = r_[_mh[0]].mean(), r_[_mh[1]].mean()
    _splits += max(x0, x1) >= 1.15 * max(min(x0, x1), 1e-3)
print(f"rest windows (400 ms before each stimulus) in which one motor L5 half exceeds the other by 1.15: "
      f"{_splits}/{len(task.trials)} ({100.0 * _splits / len(task.trials):.0f}%)")
_ws, _wr = 0, 0
for tr in task.trials:
    if tr.action and tr.action != tr.correct:
        d10, d12, _, _, _, _ = task.choice_trace(b, tr)
        if (1 if d10 >= d12 else 2) != tr.correct:
            _ws += 1          # the striatal winner itself was on the wrong side
        else:
            _wr += 1          # the striatum chose right; motor cortex read out the other action
print(f"wrong actions: {_ws + _wr} (striatal errors {_ws}: the D1 winner on the wrong side; read-out errors {_wr}: motor "
      f"against the striatal winner)")
