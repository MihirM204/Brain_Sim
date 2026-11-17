"""
Striatal decision bench (PLAN step 1): the basal ganglia ALONE, with
generated inputs that mimic what the brain delivers, to test the decision
and the learning cheaply before the brain is around them.

    python brain/bench_striatum.py --psychometric            # c = 0, 0.1, 0.2, 0.4, 0.8; 40 trials each
    python brain/bench_striatum.py --learning                # 120 trials from naive weights, seeds 1-3
    python brain/bench_striatum.py --contrast 0.4 --trials 10   # one session (what the two above run)

What it reproduces from the one-sided task brain:
- The basal-ganglia region exactly as the brain builds it (basal_ganglia.build,
  generated=False), and its input pathways taken from connectome.PATHWAYS
  (same shared fan-in split, pre/post selectors, scale, delay, lognormal
  weights), so a change to the connectome or the region reaches the bench.
- The source populations are generated spike trains, one per cell, at the
  sizes the brain has at this scale and the rates measured in the full
  brain (results/probes/probe_full_ts0.006_L0.txt): motor L5 11.1 Hz,
  prefrontal 7.4, association 7.0, sensory L5 6 Hz at rest; during the
  stimulus its column 9 Hz, the other stimulus column 5.2, the go-cue
  column 5.7 and 9 Hz during the cue; the go-cue relay patch 2.6 Hz
  between cues and 67 Hz during the 400 ms cue. Both motor halves fire
  alike (no motor-cortex loop here).
- Trial timing, stimulus order and the reward prediction error from
  world.Task. The outcome reaches a dopamine level (no dopamine cells): the
  reward or dip amplitude sets the dopamine cells' rate for 300 ms
  (0.2 nA burst: 4 -> 7 Hz, x1.75; -0.25 nA dip: a full pause), smoothed
  as neuromodulators.Modulator does (tau 500 ms), and drives
  set_dopamine() like the brain's dopamine effect.
- Learning: plasticity.CorticostriatalLearning, unchanged.
- Action = the motor channel (0 -> action 1, 2 -> action 2) whose GPi falls
  furthest in the response window relative to the 300 ms before the cue,
  provided it falls below --gpi-frac (0.6) of that baseline; else none.

Psychometric mode imposes a weight contrast c on the stimulus columns:
w/w0 = 1+c from column A onto channel-0 D1 and from column B onto channel-2
D1 (right), 1-c from A onto channel-2 and from B onto channel-0 (wrong);
no learning and no reward (dopamine stays at 1). Each c is a separate
process on the same seed (same network, same input trains, same trial
order). Proportions are given with Wilson 95% intervals.

Writes brain/results/bench_<name>.txt (one line per trial and the summary).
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
os.chdir(HERE)                      # the compiled mechanisms load from here

# The scale is set here, before any brain module reads config.json: --scale (default 1.0), never the environment
# alone, so a missing BRAIN_SCALE cannot put a run at 4.363 (review 15 Nov 2026). Child processes get --scale too.
_sc = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--scale" or x.startswith("--scale=")), None)
os.environ["BRAIN_SCALE"] = str(float(_sc or 1.0))

import progress  # noqa: E402,F401
import numpy as np  # noqa: E402
from neuron import h  # noqa: E402

RES = os.path.join(HERE, "results")

# ---- measured input rates (Hz), full one-sided task brain (see docstring)
RATES = {
    "motor_l5": 11.1, "prefrontal_l5": 7.4, "association_l5": 7.0,
    "sens_rest": 6.0, "sens_stim_col": 9.0, "sens_other_col": 5.2, "sens_go_col": 5.7, "sens_go_col_cue": 9.0,
    "sens_stim_col_resp": None, "sens_other_col_resp": None,     # response window; None = as in the stimulus period
    "go_relay_rest": 2.6, "go_relay_cue": 67.0,
}
DA_BURST_GAIN = 0.75 / 0.2      # dopamine-cell rate factor per nA of reward (0.2 nA: x1.75)
DA_DIP_GAIN = 1.0 / 0.25        # per nA of dip (-0.25 nA: rate to 0)
DA_TAU = 500.0                  # ms, as the brain's dopamine Modulator
LOOKAHEAD = 20.0                # ms of input spikes queued ahead of the simulation


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    hw = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - hw), min(1.0, c + hw)


def pct(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k:2d}/{n} = {100 * p:3.0f}% [{100 * lo:3.0f}-{100 * hi:3.0f}]"


# ------------------------------------------------------------------ generated populations
class GenPop:
    """A population of generated spike trains that looks like a Population to
    the learning rule (name, n, gids, spk_t / spk_id filled as time passes)."""
    kind = "E"

    def __init__(self, region_name, name, n, gid0):
        self.name, self.n = name, n
        self.region = region_name          # only compared by identity against the BG region
        self.gids = np.arange(gid0, gid0 + n)
        self.spk_t, self.spk_id = h.Vector(), h.Vector()
        self.targets = [[] for _ in range(n)]   # per source: (NetCon, delay)
        self._rec = 0
        self._q = 0

    def set_trains(self, trains):
        t = np.concatenate(trains) if trains else np.zeros(0)
        i = np.concatenate([np.full(len(x), k) for k, x in enumerate(trains)]) if trains else np.zeros(0, int)
        o = np.argsort(t, kind="stable")
        self.all_t, self.all_i = t[o], i[o].astype(int)

    def queue(self, t_until):
        """Queue the events of every spike with time < t_until not queued yet."""
        j = int(np.searchsorted(self.all_t, t_until))
        for t, i in zip(self.all_t[self._q:j], self.all_i[self._q:j]):
            for nc, d in self.targets[i]:
                nc.event(float(t + d - 0.1))
        self._q = j

    def record(self, t_now):
        """Append the spikes up to t_now to spk_t / spk_id (what a real population records)."""
        j = int(np.searchsorted(self.all_t, t_now, side="right"))
        if j > self._rec:
            self.spk_t.append(h.Vector(self.all_t[self._rec:j]))
            self.spk_id.append(h.Vector(self.gids[0] + self.all_i[self._rec:j].astype(float)))
            self._rec = j

    def rates(self, t0, t1):
        m = (self.all_t >= t0) & (self.all_t < t1)
        return np.bincount(self.all_i[m], minlength=self.n) / ((t1 - t0) / 1000.0)


def connect_gen(bg, pre, post, k, w, delay, kind, target, pre_idx, post_idx, label, w_cv=0.3, syn=None):
    """Region.connect() for a generated source: same synapses, weights and
    bookkeeping (ncs, nc_meta), events delivered from the trains."""
    from brain.regions.base import SYN
    tau1, tau2, erev = SYN[kind]
    target = target or ("exc" if kind.startswith("E") else "inh")
    rng = bg.rng
    pool = np.arange(pre.n) if pre_idx is None else np.asarray(pre_idx)
    count = 0
    for j in (range(post.n) if post_idx is None else post_idx):
        cell = post.cells[j]
        chosen = rng.choice(pool, size=min(k, len(pool)), replace=False)
        segs = bg._targets(cell, target)
        syns = []
        for seg in segs:
            if syn is not None:
                s = syn(seg)
            else:
                s = h.Exp2Syn(seg)
                s.tau1, s.tau2, s.e = tau1, tau2, erev
            syns.append(s)
        cell.attach(*syns)
        for i in chosen:
            s = syns[rng.integers(len(syns))]
            nc = h.NetCon(None, s)
            nc.weight[0] = w * rng.lognormal(0, w_cv) if w_cv else w
            nc.delay = 0.1                # as Region.drive(): events are queued at t + delay - 0.1
            d = rng.uniform(*delay) if isinstance(delay, (tuple, list)) else delay
            cell.attach(nc)
            bg._wire_w = getattr(bg, "_wire_w", {})
            bg._wire_w[id(nc)] = nc.weight[0]
            pre.targets[int(i)].append((nc, d))
            bg.ncs.setdefault(label, []).append(nc)
            bg.nc_meta.setdefault(label, []).append((pre, int(i), post, int(j)))
            count += 1
    bg.n_syn[label] = bg.n_syn.get(label, 0) + count
    return count


def wire_bg(bg, pops):
    """Wire the BG ports from the generated populations exactly as
    assembly.Brain wires them from the real ones (connectome.PATHWAYS)."""
    from brain import connectome
    live_p = [p for p in connectome.PATHWAYS
              if p.dst_region == "basal_ganglia" and (p.src_region, p.src_pop) in pops and not p.cross]

    def sel_post(sel):
        if sel is None:
            return None
        ch = int(sel[2:])
        return lambda pop: bg.channels[ch][pop.name] if pop.name in bg.channels[ch] else None

    def sel_pre(pop, sel):
        if sel is None:
            return None
        if sel[0] in "ht" and sel[1:].isdigit():
            return np.array_split(np.arange(pop.n), 2 if sel[0] == "h" else 3)[int(sel[1:])]
        raise ValueError(sel)

    def keys(p):
        f = sel_post(p.post)
        out = {}
        for j, s in enumerate(bg.ports.get(p.dst_port, [])):
            if s.get("shared"):
                idx = f(s["post"]) if f else None
                out[j] = (p.dst_port, j, None if idx is None else tuple(np.asarray(idx).tolist()))
        return out

    n_into, seen, lines = {}, {}, []
    for p in live_p:
        for key in keys(p).values():
            n_into[key] = n_into.get(key, 0.0) + p.share
    for p in live_p:
        pre = pops[(p.src_region, p.src_pop)]
        pidx = sel_pre(pre, p.pre)
        fpost = sel_post(p.post)
        share = {}
        for j, key in keys(p).items():
            c = seen.get(key, 0.0)
            seen[key] = c + p.share
            share[j] = (c, p.share, n_into[key])
        label = f"L.{p.src_region}.{p.src_pop}->L.basal_ganglia:{p.dst_port}"
        n = 0
        for j, s in enumerate(bg.ports.get(p.dst_port, [])):
            if s.get("shared"):
                c, part, total = share.get(j, (0.0, 1.0, 1.0))
                kk = int(np.floor(s["k"] * (c + part) / total + 1e-9)) - int(np.floor(s["k"] * c / total + 1e-9))
                if kk == 0:
                    continue
            else:
                kk = s["k"] if p.k is None else p.k
            post_idx = fpost(s["post"]) if fpost else None
            n += connect_gen(bg, pre, s["post"], kk, s["w"] * p.scale, s["delay"] if p.delay is None else p.delay,
                             s["kind"], s["target"], pidx, s["post_idx"] if post_idx is None else post_idx, label,
                             syn=s.get("syn"))
        lines.append(f"  {p.src_region}.{p.src_pop}{'[' + p.pre + ']' if p.pre else ''} -> {p.dst_port}"
                     f"{'[' + p.post + ']' if p.post else ''}: {n} synapses")
    return lines


# ------------------------------------------------------------------ one session
class Shim:
    """What CorticostriatalLearning and Task.reward ask of a Brain."""
    class _Mod:
        level = 1.0

    class _Pop:
        cells = []

    def __init__(self, bg):
        self.bg = bg
        self.da = Shim._Mod()
        self.brainstem = type("BS", (), {"mods": {"dopamine": self.da}, "pops": {"dopamine": Shim._Pop()}})()

    def region(self, side, module):
        return self.bg if module == "basal_ganglia" else self.brainstem if module == "brainstem" else None


KNOBS = ("ctx_w", "go_w", "nmda", "lateral", "stim_hz", "iti", "wrong_r", "elig", "a_cov", "sens_from", "none_feedback",
         "replay", "surrogate", "fs_w", "fs_msn", "sens_share", "cortex_gain", "homeo", "homeo_settle", "homeo_g0",
         "homeo_mini", "homeo_target")


def knob_args(a):
    """The model/input overrides of a driver, passed on to its sessions."""
    out = []
    for k in KNOBS:
        v = getattr(a, k)
        if v is not None:
            out += [f"--{k.replace('_', '-')}", str(v)]
    return out


def knob_text(a):
    from brain.regions import basal_ganglia as bgm
    import brain.world as world
    return (f"cortex->MSN x{bgm.CTX_MSN_SCALE:g}, go cue x{bgm.TS_SCALE:g}, NMDA ratio {bgm.NMDA_RATIO:g}, "
            f"lateral x{a.lateral if a.lateral is not None else 1.0:g}, stimulus column {RATES['sens_stim_col']:g} Hz"
            + (f" (sensory L5 from {a.sens_from}: stimulus period {RATES['sens_stim_col']:.1f} / {RATES['sens_other_col']:.1f}"
               f" / {RATES['sens_go_col']:.1f}, response {resp('stim'):.1f} / {resp('other'):.1f} / {RATES['sens_go_col_cue']:.1f},"
               f" rest {RATES['sens_rest']:.1f} Hz)" if a.sens_from else "") + ", "
            f"ITI {world.ITI_MS:g} ms, wrong-action r {world.OUTCOME['wrong']:g}, "
            f"no-action feedback {'on' if world.NONE_FEEDBACK else 'off'}, eligibility {a.elig or 'default'}"
            + (f" (A_COV {a.a_cov:g})" if a.a_cov is not None else "")
            + (f"; INPUT REPLAYED from {a.replay} (brain recording, open loop)" if getattr(a, "replay", None) else "")
            + (f", surrogates for {a.surrogate}" if getattr(a, "surrogate", None) else "")
            + (f"; cortex->FS {a.fs_w:g} uS" if getattr(a, "fs_w", None) is not None else "")
            + (f"; FS->MSN {a.fs_msn:g} uS" if getattr(a, "fs_msn", None) is not None else "")
            + (f"; sensory share {a.sens_share:g}" if getattr(a, "sens_share", None) is not None else "")
            + (f"; cortical input x{a.cortex_gain:g} (robustness)" if getattr(a, "cortex_gain", None) is not None else "")
            + (f"; HOMEOSTASIS on (settle <= {a.homeo_settle or 40}"
               + (f", gains from {a.homeo_g0}" if getattr(a, "homeo_g0", None) else "") + ")"
               if getattr(a, "homeo", None) == "on" else ""))


def resp(col):
    """Sensory L5 rate of the stimulus ('stim') or other ('other') column in the response window."""
    v = RATES[f"sens_{col}_col_resp"]
    return RATES[f"sens_{col}_col"] if v is None else v


def apply_knobs(a):
    """Override the model constants for this session (None = keep the model's value)."""
    from brain.regions import basal_ganglia as bgm
    import brain.world as world
    if a.ctx_w is not None:
        bgm.CTX_MSN_SCALE = a.ctx_w
    if a.go_w is not None:
        bgm.TS_SCALE = a.go_w
    if a.nmda is not None:
        bgm.NMDA_RATIO = a.nmda
    if a.stim_hz is not None:
        RATES["sens_stim_col"] = a.stim_hz
    if a.sens_from is not None:
        # measured sensory L5 rates per epoch from probe_sensory.py: stimulus period and response
        # window separately, (stimulus column, other stimulus column, go column), and rest
        pr = json.load(open(a.sens_from if os.path.isabs(a.sens_from) else os.path.join(ROOT, a.sens_from)))
        (RATES["sens_stim_col"], RATES["sens_other_col"], RATES["sens_go_col"]) = pr["l5_stim"]
        (RATES["sens_stim_col_resp"], RATES["sens_other_col_resp"], RATES["sens_go_col_cue"]) = pr["l5_resp"]
        RATES["sens_rest"] = float(np.mean(pr["l5_rest"]))
    if a.iti is not None:
        world.ITI_MS = a.iti
    if a.wrong_r is not None:
        world.OUTCOME["wrong"] = a.wrong_r
    if a.none_feedback is not None:
        world.NONE_FEEDBACK = a.none_feedback == "on"
    if a.a_cov is not None:
        from brain import plasticity
        plasticity.A_COV = a.a_cov
    if getattr(a, "sens_share", None) is not None:
        from brain import connectome
        connectome.PATHWAYS = [p._replace(share=a.sens_share) if (p.src_region == "sensory_cortex"
                               and p.dst_region == "basal_ganglia" and p.dst_port == "cortex") else p
                               for p in connectome.PATHWAYS]


def build_bg(a, tstop):
    from brain.regions import basal_ganglia as bgm
    kw = {}
    if a.fs_w is not None:
        kw["fs_cortex_w"] = a.fs_w
    if a.fs_msn is not None:
        kw["fs_msn_w"] = a.fs_msn
    bg = bgm.build(threads=a.threads, seed=a.seed, tstop=tstop, generated=False,
                   lateral=1.0 if a.lateral is None else a.lateral, **kw)
    bg.name, bg.side, bg.module = "L.basal_ganglia", "L", "basal_ganglia"
    return bg


def replay_trains(rec, key, n, task):
    """Per-cell spike trains for a bench task, cut from a brain recording (probe_decision.py --record):
    each bench trial gets a recorded trial with the same stimulus (cycling through them), time-shifted;
    the settling period before the first trial is copied as recorded. Every trial has the same structure
    (t0 .. t_end), so the segments line up exactly."""
    t_all, i_all = rec[f"{key}|t"], rec[f"{key}|i"]
    if int(rec[f"{key}|n"]) != n:
        raise SystemExit(f"replay: {key} has {int(rec[f'{key}|n'])} cells in the recording, {n} in the bench (scale?)")
    r_tr, r_st = rec["trials"], [str(x) for x in rec["stimuli"]]
    rec_len = {round(float(b - a_), 3) for a_, b in r_tr}
    longest = max(tr.t_end - tr.t0 for tr in task.trials)
    if len(rec_len) != 1 or longest > min(rec_len) + 1e-6 or abs(r_tr[0][0] - task.trials[0].t0) > 1e-6:
        raise SystemExit(f"replay: trial structure differs from the recording (recorded lengths {sorted(rec_len)} ms, "
                         f"longest bench trial {longest:.0f} ms, first trial {r_tr[0][0]:.0f} vs {task.trials[0].t0:.0f} ms)")
    by_stim = {s_: [j for j, x in enumerate(r_st) if x == s_] for s_ in "AB"}
    seg_t, seg_i = [t_all[t_all < r_tr[0][0]]], [i_all[t_all < r_tr[0][0]]]
    used = {"A": 0, "B": 0}
    for tr in task.trials:
        j = by_stim[tr.stimulus][used[tr.stimulus] % len(by_stim[tr.stimulus])]
        used[tr.stimulus] += 1
        a_ = r_tr[j][0]
        b = a_ + (tr.t_end - tr.t0)            # a mini-trial takes the first part of the recorded trial
        m = (t_all >= a_) & (t_all < b)
        seg_t.append(t_all[m] - a_ + tr.t0)
        seg_i.append(i_all[m])
    t_, i_ = np.concatenate(seg_t), np.concatenate(seg_i)
    return [np.sort(t_[i_ == k]) for k in range(n)]


def surrogate(train, edges, rng):
    """The same number of spikes in each epoch (between consecutive edges), at uniformly redrawn times."""
    cnt, _ = np.histogram(train, edges)
    return np.sort(np.concatenate([rng.uniform(edges[k], edges[k + 1], c) for k, c in enumerate(cnt) if c] or [np.zeros(0)]))


def gain_train(train, g, rng, jitter=2.0):
    """Thin a spike train to fraction g of its spikes (g < 1), or add (g - 1) x as many spikes as copies of
    randomly chosen own spikes jittered by +-jitter ms (g > 1): the rate scales, the timing structure stays."""
    if g < 1:
        return train[rng.random(len(train)) < g]
    extra = rng.choice(train, size=rng.binomial(len(train), g - 1)) if len(train) else np.zeros(0)
    return np.sort(np.concatenate([train, extra + rng.uniform(-jitter, jitter, len(extra))]))


def make_pops(nn):
    spec = {("motor_cortex", "l5"): nn("motor_cortex", "l5"), ("prefrontal_cortex", "l5"): nn("prefrontal_cortex", "l5"),
            ("association_cortex", "l5"): nn("association_cortex", "l5"), ("sensory_cortex", "l5"): nn("sensory_cortex", "l5"),
            ("thalamus", "sensory_relay"): nn("thalamus", "sensory_relay")}
    pops, gid0 = {}, 10_000_000
    for (reg, pop), n in spec.items():
        pops[(reg, pop)] = GenPop(f"L.{reg}", pop, n, gid0)
        gid0 += n
    return pops


def ratios_of(bg):
    """w / w-at-wiring of every learnable cortex -> MSN synapse, per label (dopamine gain removed);
    plus, per label, "<label>|pre" (presynaptic cell index) and "<label>|post" (channel x 10 +
    1 for a D1 / 2 for a D2 target cell), so weights can be read by channel."""
    out = {}
    for label, ncs in bg.ncs.items():
        if not label.endswith("basal_ganglia:cortex"):
            continue
        out[label] = np.array([nc.weight[0] / bg._wire_w[id(nc)] for nc in ncs])
        out[label + "|pre"], out[label + "|post"] = synapse_index(bg, label)
    return out


def synapse_index(bg, label):
    """Presynaptic index and post code (channel x 10 + 1 D1 / 2 D2, -1 elsewhere) of each NetCon under label."""
    pre, post = [], []
    for (p, i, q, j) in bg.nc_meta[label]:
        pre.append(i)
        ch = next((c for c, chan in enumerate(bg.channels) if q.name in chan and j in chan[q.name]), None)
        kind = {"msn_d1": 1, "msn_d2": 2}.get(q.name)
        post.append(-1 if ch is None or kind is None else ch * 10 + kind)
    return np.array(pre), np.array(post)


def impose(bg, path, sens_only=False):
    """Multiply the cortex -> MSN weights by saved ratios (same seed = same synapses).
    sens_only: only the sensory-cortex synapses; the others stay at 1."""
    saved = np.load(path)
    n = 0
    for label, ncs in bg.ncs.items():
        if not label.endswith("basal_ganglia:cortex"):
            continue
        if sens_only and not label.startswith("L.sensory_cortex"):
            continue
        r = saved[label]
        assert len(r) == len(ncs), f"{label}: {len(r)} saved weights for {len(ncs)} synapses (different build?)"
        for nc, x in zip(ncs, r):
            nc.weight[0] *= float(x)
        n += len(ncs)
    return n


def drive_table(bg, pops, cols, stim_rates):
    """AMPA-equivalent drive (sum of weight x presynaptic rate, uS*Hz, per D1 cell)
    onto the D1 cells of channels 0 and 2 in the response window of an A and a B
    trial, by source; and the stimulus-specific share, for imposed contrasts c."""
    R = stim_rates
    relay_patch = set(np.array_split(np.arange(pops[("thalamus", "sensory_relay")].n), 3)[2].tolist())

    def rate(pre, i, stim):
        key = (pre.region[2:], pre.name)
        if key == ("thalamus", "sensory_relay"):
            return R["go_relay_cue"] if i in relay_patch else 0.0
        if key == ("sensory_cortex", "l5"):
            if i in cols[2]:
                return R["sens_go_col_cue"]
            return resp("stim") if (i in cols[0]) == (stim == "A") else resp("other")     # response window
        return {("motor_cortex", "l5"): R["motor_l5"], ("prefrontal_cortex", "l5"): R["prefrontal_l5"],
                ("association_cortex", "l5"): R["association_l5"]}[key]

    ch = bg.channels
    out = {}
    for stim in "AB":
        for c in (0, 2):
            n1 = len(ch[c]["msn_d1"])
            parts = {}
            for label, metas in bg.nc_meta.items():
                if not label.startswith("L."):
                    continue
                for nc, (pre, i, post, j) in zip(bg.ncs[label], metas):
                    if post.name != "msn_d1" or j not in ch[c]["msn_d1"]:
                        continue
                    src = pre.region[2:] + "." + pre.name
                    if src == "sensory_cortex.l5":
                        src += ".col" + "ABG"[0 if i in cols[0] else 1 if i in cols[1] else 2]
                    parts[src] = parts.get(src, 0.0) + nc.weight[0] * rate(pre, i, stim) / n1
            out[(stim, c)] = parts
    lines = ["drive onto D1 in the response window (sum w x rate per D1 cell, uS*Hz, AMPA-equivalent):"]
    for (stim, c), parts in out.items():
        tot = sum(parts.values())
        lines.append(f"  stimulus {stim}, channel {c}: total {tot:.3f}  " +
                     ", ".join(f"{k} {v:.3f} ({100 * v / tot:.0f}%)" for k, v in sorted(parts.items())))
    # stimulus-specific part: what a contrast c on the A/B column weights adds to the right
    # channel and takes from the wrong one (A trial, channel 0 right, channel 2 wrong)
    p0, p2 = out[("A", 0)], out[("A", 2)]
    shares = {}
    for c in (0.0, 0.2, 0.4, 0.8):
        right = sum(v for k, v in p0.items()) + c * (p0.get("sensory_cortex.l5.colA", 0) - p0.get("sensory_cortex.l5.colB", 0))
        wrong = sum(v for k, v in p2.items()) - c * (p2.get("sensory_cortex.l5.colA", 0) - p2.get("sensory_cortex.l5.colB", 0))
        shares[c] = (right - wrong) / right
    lines.append("  stimulus-specific share of the right channel's drive ((right - wrong) / right, A trial): " +
                 ", ".join(f"c={c:g} {100 * s:.1f}%" for c, s in shares.items()))
    sc = sum(v for k, v in p0.items() if k.endswith("colA") or k.endswith("colB")) / sum(p0.values())
    lines.append(f"  sensory A+B columns: {100 * sc:.1f}% of the drive at c=0")
    return lines, shares


MIN_TRIALS_BEFORE_STOP = 80     # never stop a learning run earlier (the weight table needs the trials)


def session(a):
    from brain import live
    from brain.regions.base import CONFIG, simulate
    from brain.world import Task
    from brain.assembly import _throttled

    apply_knobs(a)
    scale = CONFIG.get("scale", 1.0)
    nn = lambda module, pop: int(round(CONFIG[module][pop] * scale))
    n_settle = (40 if a.homeo_settle is None else a.homeo_settle) if a.homeo == "on" else 0
    from brain import plasticity as _pl
    task = Task(n_trials=a.trials + n_settle, delay=0.0, seed=a.seed,
                itis=([_pl.HOMEO_SETTLE_ITI] * n_settle + [None] * a.trials) if n_settle and a.homeo_mini == "on" else None)
    tstop = task.tstop
    bg = build_bg(a, tstop)
    rng = np.random.default_rng(a.seed + 5000)

    # source populations
    pops = make_pops(nn)
    from brain.regions.base import Region

    def train(fn):
        return Region.modulated_times(rng, fn, 0, tstop)

    def piecewise(rest, events):
        def fn(t):
            for t0, t1, r in events:
                if t0 <= t < t1:
                    return r
            return rest
        return fn

    R = RATES
    cue = [(tr.t_go, tr.t_go + 400.0) for tr in task.trials]
    pops[("motor_cortex", "l5")].set_trains([train(lambda t: R["motor_l5"]) for _ in range(pops[("motor_cortex", "l5")].n)])
    pops[("prefrontal_cortex", "l5")].set_trains([train(lambda t: R["prefrontal_l5"]) for _ in range(pops[("prefrontal_cortex", "l5")].n)])
    pops[("association_cortex", "l5")].set_trains([train(lambda t: R["association_l5"]) for _ in range(pops[("association_cortex", "l5")].n)])
    sens = pops[("sensory_cortex", "l5")]
    cols = np.array_split(np.arange(sens.n), 3)          # A, B, go-cue column (the t0/t1/t2 thirds)
    tr_s = []
    for i in range(sens.n):
        col = next(c for c in range(3) if i in cols[c])
        ev = []
        for tr in task.trials:
            if col == 2:
                ev += [(tr.t0, tr.t_go, R["sens_go_col"]), (tr.t_go, tr.t_go + 400.0, R["sens_go_col_cue"])]
            else:
                mine = (tr.stimulus == "A") == (col == 0)
                ev.append((tr.t0, tr.t_go, R["sens_stim_col"] if mine else R["sens_other_col"]))
                ev.append((tr.t_go, tr.t_stim_off, resp("stim") if mine else resp("other")))
        tr_s.append(train(piecewise(R["sens_rest"], ev)))
    sens.set_trains(tr_s)
    relay = pops[("thalamus", "sensory_relay")]
    go_patch = set(np.array_split(np.arange(relay.n), 3)[2].tolist())
    relay.set_trains([train(piecewise(R["go_relay_rest"], [(t0, t1, R["go_relay_cue"]) for t0, t1 in cue]))
                      if i in go_patch else np.zeros(0) for i in range(relay.n)])
    if a.replay:          # the brain's recorded striatal input instead of generated trains (open loop)
        rec = np.load(a.replay if os.path.isabs(a.replay) else os.path.join(ROOT, a.replay))   # paths from the repo root
        sur = set((a.surrogate or "").split(",")) - {""}
        if "all" in sur:
            sur = {"motor", "prefrontal", "association", "sensory"}
        edges = [0.0] + [x for tr in task.trials for x in (tr.t0, tr.t_go, tr.t_resp_end)] + [task.trials[-1].t_end, task.tstop]
        srng = np.random.default_rng(a.seed + 7000)
        for key in [k for k in pops if f"{k[0]}.{k[1]}|t" not in rec.files]:
            del pops[key]          # not in the recorded brain (reduced loop): not wired, so the shared fan-in
                                   # splits over the same pathways as in that brain
        for (reg, pp), gp in pops.items():
            trains = replay_trains(rec, f"{reg}.{pp}", gp.n, task)
            if ("relay" if reg == "thalamus" else reg.split("_")[0]) in sur:
                trains = [surrogate(x, edges, srng) for x in trains]
            if a.cortex_gain is not None and reg != "thalamus":
                trains = [gain_train(x, a.cortex_gain, srng) for x in trains]
            gp.set_trains(trains)
    wiring = wire_bg(bg, pops)
    if a.impose:
        n_imp = impose(bg, a.impose, a.sens_only)
        wiring.append(f"  imposed learned weights from {a.impose} on {n_imp} synapses"
                      f"{' (sensory only; motor/prefrontal/association at 1)' if a.sens_only else ''}")
    wiring.append("  model: " + knob_text(a))

    # imposed contrast on the stimulus columns -> D1 (psychometric)
    if a.contrast:
        c = a.contrast
        for label, metas in bg.nc_meta.items():
            if not label.startswith("L.sensory_cortex.l5->"):
                continue
            for nc, (pre, i, post, j) in zip(bg.ncs[label], metas):
                if post.name != "msn_d1" or i in cols[2]:
                    continue
                ch = 0 if j in bg.channels[0]["msn_d1"] else 2 if j in bg.channels[2]["msn_d1"] else None
                if ch is None:
                    continue
                right = (i in cols[0]) == (ch == 0)
                nc.weight[0] *= (1 + c) if right else (1 - c)

    gens = list(pops.values())
    bg._queue_events = lambda: [g.queue(LOOKAHEAD) for g in gens]   # first window, right after finitialize
    shim = Shim(bg)
    learner = None
    if a.learn:
        from brain.plasticity import CorticostriatalLearning
        learner = CorticostriatalLearning(shim, side="L", rule=a.elig)
    from brain import plasticity
    homeo, eta_learn = None, (learner.eta if learner else None)
    if a.homeo == "on":             # homeostatic scaling of the MSNs' cortical input (review 17 Nov 2026, 00:55)
        g0 = None
        if a.homeo_g0:
            z = np.load(a.homeo_g0 if os.path.isabs(a.homeo_g0) else os.path.join(ROOT, a.homeo_g0))
            g0 = {"msn_d1": z["msn_d1"], "msn_d2": z["msn_d2"]}
        homeo = plasticity.HomeostaticScaling(bg, learner, g_init=g0)
        if learner and n_settle:
            learner.eta = 0.0       # no dopamine-driven learning while settling
    set_da = _throttled(bg.set_dopamine)
    da_state = {"t": 0.0, "rate": 1.0, "inst": [(0.0, 1.0)]}     # piecewise dopamine-cell rate factor

    def feed_and_da(t):
        for g in gens:
            g.record(t)
            g.queue(t + LOOKAHEAD)
        dt = t - da_state["t"]
        if dt > 0:
            inst = 1.0
            for t0, t1, f in da_state["inst"][1:]:
                if t0 <= t < t1:
                    inst = f
            da_state["rate"] += (1 - np.exp(-dt / DA_TAU)) * (inst - da_state["rate"])
            da_state["t"] = t
            shim.da.level = float(np.clip(da_state["rate"], 0.0, 3.0))
            set_da(shim.da.level)

    score = {"right": 0, "wrong": 0, "none": 0, "n": 0}
    cur = {"tr": None}

    def note(t):
        tr = cur["tr"]
        if tr is None:
            return
        step = ("waiting" if t < tr.t0 else "stimulus " + tr.stimulus if t < tr.t_go else
                "go cue / response" if t < tr.t_resp_end else "outcome")
        live.note(f"bench c={a.contrast:g}{' learning' if a.learn else ''}  trial {tr.index + 1}/{len(task.trials)}  "
                  f"stimulus {tr.stimulus} (wants {tr.correct})  {step}  |  right {score['right']}/{score['n']}, "
                  f"none {score['none']}, dopamine {shim.da.level:.2f}")

    callbacks = [feed_and_da] + ([learner.step] if learner else []) + [note]
    live.reset_learning()
    A_cells, B_cells = list(cols[0]), list(cols[1])

    def d1_map():
        m = learner.mapping(sens, [A_cells, B_cells], [{"d1": bg.channels[k]["msn_d1"], "d2": bg.channels[k]["msn_d2"]}
                                                       for k in (0, 2)])
        return {"A1": m[(0, 0, "d1")], "A2": m[(0, 1, "d1")], "B1": m[(1, 0, "d1")], "B2": m[(1, 1, "d1")]}
    d1, d2, fs, gpi = (bg.pops[k] for k in ("msn_d1", "msn_d2", "striatal_fs", "gpi"))
    ch = bg.channels
    out, rest = [], []
    premature = []
    per_trial = []
    d2_win, d2_w = [], []          # per trial: D2 rate in the response window (both action channels), mean D2 w/w0 per channel
    if learner:
        is_d2 = learner.sign < 0
        d2_mask = [is_d2 & np.isin(learner.post_idx, ch_[ "msn_d2"]) for ch_ in (bg.channels[0], bg.channels[2])]
    t_wall = time.time()
    first = True
    stopped, certain, run_verdict = None, None, None      # early stop (PLAN, operating rules 15 Nov / 16 Nov 2026)
    n_plan = a.trials                # scored trials (the settling trials of homeostasis come first and are not scored)
    settle_end = 0 if homeo is None else None
    prev_end = 0.0
    for tr in task.trials:
        cur["tr"] = tr
        simulate([bg], tr.t_resp_end, show=False, threads=a.threads, name="bench_striatum",
                 callbacks=callbacks, t_start=None if first else True)
        first = False
        span = (max(prev_end, tr.t_resp_end - (tr.t_end - tr.t0)), tr.t_resp_end)   # one trial's length
        prev_end = tr.t_resp_end
        if settle_end is None:            # homeostatic settling: go cue, no reward, no learning, not scored
            homeo.params = dict(plasticity.HOMEO_SETTLE)
            homeo.target = dict(plasticity.HOMEO_TARGET_WIN if a.homeo_target == "window" else
                                plasticity.HOMEO_TARGET_SHORT if a.homeo_mini == "on" else plasticity.HOMEO_TARGET)
            h_ = homeo.update(*((tr.t_go, tr.t_resp_end) if a.homeo_target == "window" else span))
            hl = (f"settle {tr.index + 1:3d}  D1 {h_['msn_d1'][0]:5.2f} Hz (avg {h_['msn_d1'][1]:5.2f}) g {h_['msn_d1'][2]:.3f}"
                  f"  D2 {h_['msn_d2'][0]:5.2f} Hz (avg {h_['msn_d2'][1]:5.2f}) g {h_['msn_d2'][2]:.3f}"
                  f"  rest D1 {d1.rates(tr.t0 - 300.0, tr.t0).mean():.2f} D2 {d2.rates(tr.t0 - 300.0, tr.t0).mean():.2f}"
                  f"  [{time.time() - t_wall:4.0f} s]")
            out.append(hl)
            print(hl, flush=True)
            steady = homeo.settled(n=2, tol=plasticity.HOMEO_SETTLED_TOL)
            if steady or tr.index + 1 >= n_settle:
                settle_end = tr.index + 1
                homeo.params = dict(eta=plasticity.HOMEO_ETA, tau=plasticity.HOMEO_TAU, max_step=plasticity.HOMEO_MAX_STEP)
                homeo.target = dict(plasticity.HOMEO_TARGET_WIN if a.homeo_target == "window" else plasticity.HOMEO_TARGET)
                if a.homeo_mini == "on" and a.homeo_target != "window":
                    homeo.ravg = {k_: v_ * (plasticity.HOMEO_TARGET[k_] / plasticity.HOMEO_TARGET_SHORT[k_])
                                  for k_, v_ in homeo.ravg.items()}     # carry the average over to the full cycle
                if learner:
                    learner.eta = eta_learn
                np.savez(os.path.join(RES, "bench", f"{a.name or 'session'}_settled_gains.npz"),
                         msn_d1=homeo.g["msn_d1"], msn_d2=homeo.g["msn_d2"])     # usable at once by --homeo-g0
                msg = (f"settled after {settle_end} {'mini-' if a.homeo_mini == 'on' else 'full '}trials ({'gains steady' if steady else 'limit reached'}): "
                       f"mean g D1 {homeo.g['msn_d1'].mean():.3f}, D2 {homeo.g['msn_d2'].mean():.3f}")
                out.append(msg)
                print(msg, flush=True)
            continue
        if homeo is not None:
            homeo.update(*((tr.t_go, tr.t_resp_end) if a.homeo_target == "window" else span))
        w0, w1 = tr.t_go, tr.t_resp_end
        g_base = gpi.rates(tr.t_go - 300.0, tr.t_go)
        g_win = gpi.rates(w0, w1)
        gb = [g_base[ch[c]["gpi"]].mean() for c in (0, 2)]
        gw = [g_win[ch[c]["gpi"]].mean() for c in (0, 2)]
        fall = [gb[k] - gw[k] for k in (0, 1)]
        # premature action (review 15 Nov 2026): a channel's GPi falls below gpi_frac x its pre-stimulus rate
        # during the stimulus-only period before the go cue
        g_pre = gpi.rates(tr.t0 - 300.0, tr.t0)
        g_stim = gpi.rates(tr.t0, tr.t_go)
        premature.append(any(g_stim[ch[c]["gpi"]].mean() < a.gpi_frac * g_pre[ch[c]["gpi"]].mean() for c in (0, 2)))
        k = int(np.argmax(fall))
        action = (1 if k == 0 else 2) if gw[k] < a.gpi_frac * gb[k] else 0
        tr.action = action
        verdict = "none" if action == 0 else ("right" if action == tr.correct else "wrong")
        score[verdict] += 1
        score["n"] += 1
        r1 = d1.rates(w0, w1)
        r2 = d2.rates(w0, w1)
        rf = fs.rates(w0, w1).mean()
        d2_win.append(float(np.mean([r2[ch[c]["msn_d2"]].mean() for c in (0, 2)])))
        if learner:
            wr = learner.weights()
            d2_w.append([float(wr[m].mean()) for m in d2_mask])
        rest.append((d1.rates(tr.t0 - 300.0, tr.t0).mean(), d2.rates(tr.t0 - 300.0, tr.t0).mean(),
                     gpi.rates(tr.t0 - 300.0, tr.t0).mean()))
        per_trial.append(dict(action=action, d1=[float(r1[ch[c]["msn_d1"]].mean()) for c in (0, 2)],
                              gpi_ratio=[float(gw[k_] / max(gb[k_], 1e-6)) for k_ in (0, 1)],
                              rest_d1=float(rest[-1][0]), rest_d2=float(rest[-1][1])))
        amp = 0.0
        if a.learn:
            amp = task.reward(shim, tr, action)
            f = 1 + (DA_BURST_GAIN * amp if amp > 0 else DA_DIP_GAIN * amp)
            da_state["inst"].append((tr.t_resp_end, tr.t_resp_end + 300.0, max(0.0, f)))
        line = (f"trial {tr.index + 1:3d}  {tr.stimulus} (wants {tr.correct})  action {action}  {verdict:<5}  "
                f"D1 {r1[ch[0]['msn_d1']].mean():4.1f}/{r1[ch[2]['msn_d1']].mean():4.1f}  "
                f"D2 {r2[ch[0]['msn_d2']].mean():4.1f}/{r2[ch[2]['msn_d2']].mean():4.1f}  FS {rf:4.1f}  "
                f"GPi {gb[0]:3.0f}->{gw[0]:3.0f} / {gb[1]:3.0f}->{gw[1]:3.0f} Hz  rest D1 {rest[-1][0]:.2f} D2 {rest[-1][1]:.2f}"
                + (f"  outcome {amp:+.2f} nA  da {shim.da.level:.2f}" if a.learn else "")
                + f"  [{time.time() - t_wall:4.0f} s]")
        out.append(line)
        print(line, flush=True)
        live.learning([{"right": "good", "wrong": "bad"}.get(v, "none") for v in
                       ("none" if t.action == 0 else ("right" if t.action == t.correct else "wrong")
                        for t in task.trials[:tr.index + 1])],
                      d1_map() if learner else None, len(task.trials), shim.da.level)
        if a.learn and a.early_stop and certain is None:
            # the exact two-window rule (world.Task.run_verdict: pass at 80, else the 120-trial criterion)
            scored_ = task.trials[settle_end:tr.index + 1]
            n_done = len(scored_)
            st, note = Task.run_verdict([t.action == t.correct for t in scored_], n_plan)
            if st:
                run_verdict, certain = st, note
                if st == "fail" and a.stop_file:
                    open(a.stop_file, "a").write(f"{a.name} {certain}\n")
                if n_done < n_plan:
                    stopped = f"stopped at trial {n_done}: {certain}"
        if a.learn and a.early_stop and not stopped and a.stop_file and os.path.exists(a.stop_file) \
                and MIN_TRIALS_BEFORE_STOP <= tr.index + 1 < n_plan:
            stopped = f"stopped at trial {tr.index + 1}: another seed of this condition failed ({open(a.stop_file).read().strip()})"
        if stopped:
            print(stopped, flush=True)
            break
        if score["n"] >= a.trials:
            break
    task.trials = [t for t in task.trials if t.action is not None]     # the trials run (all, unless stopped early)
    if a.learn:          # let the last outcome be learned
        simulate([bg], task.trials[-1].t_end + 200.0, show=False, threads=a.threads, name="bench_striatum", callbacks=callbacks, t_start=True)
    wall = time.time() - t_wall

    rest = np.array(rest)
    res = dict(contrast=a.contrast, learn=a.learn, seed=a.seed, scale=scale, trials=len(task.trials),
               right=score["right"], wrong=score["wrong"], none=score["none"],
               rest_d1=float(rest[:, 0].mean()), rest_d2=float(rest[:, 1].mean()), rest_gpi=float(rest[:, 2].mean()),
               wall=wall, s_per_trial=wall / len(task.trials),
               d2_win=d2_win, d2_w=d2_w, n_plan=n_plan, premature=premature, stopped=stopped, certain=certain, verdict=run_verdict, per_trial=per_trial,
               verdicts=["none" if t.action == 0 else ("right" if t.action == t.correct else "wrong") for t in task.trials],
               stimuli="".join(t.stimulus for t in task.trials))
    if learner:
        A = list(cols[0]); B = list(cols[1])
        m = learner.mapping(sens, [A, B], [{"d1": ch[k]["msn_d1"], "d2": ch[k]["msn_d2"]} for k in (0, 2)])
        res["weights"] = {f"{'AB'[g]}->ch{[0, 2][c]}.{n}": v for (g, c, n), v in m.items()}
        res["weights_all"] = learner.summary()
        if a.save_weights:
            bg.set_dopamine(1.0)                  # weights without the dopamine gain
            np.savez(a.save_weights, **ratios_of(bg))
    head = [f"bench_striatum  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  seed {a.seed}  contrast {a.contrast:g}  "
            f"learning {'on' if a.learn else 'off'}  gpi_frac {a.gpi_frac:g}  {len(task.trials)} trials",
            f"inputs (Hz): {json.dumps(RATES)}", "wiring:"] + wiring
    if homeo is not None:
        gname = a.name or "session"
        np.savez(os.path.join(RES, "bench", f"{gname}_gains.npz"), msn_d1=homeo.g["msn_d1"], msn_d2=homeo.g["msn_d2"])
        res["homeo"] = dict(settle_trials=settle_end, g_d1=float(homeo.g["msn_d1"].mean()), g_d2=float(homeo.g["msn_d2"].mean()),
                            g_d1_range=[float(homeo.g["msn_d1"].min()), float(homeo.g["msn_d1"].max())],
                            g_d2_range=[float(homeo.g["msn_d2"].min()), float(homeo.g["msn_d2"].max())],
                            ravg_d1=float(homeo.ravg["msn_d1"].mean()), ravg_d2=float(homeo.ravg["msn_d2"].mean()))
    tail = ([stopped] if stopped else []) + [f"right {pct(score['right'], score['n'])}   wrong {pct(score['wrong'], score['n'])}   none {pct(score['none'], score['n'])}",
            f"rest (300 ms before each stimulus): D1 {res['rest_d1']:.2f} Hz, D2 {res['rest_d2']:.2f} Hz, GPi {res['rest_gpi']:.0f} Hz",
            f"wall {wall:.0f} s, {res['s_per_trial']:.1f} s per trial"]
    if homeo is not None:
        hh = res["homeo"]
        tail.append(f"homeostasis: settled after {hh['settle_trials']} trials; gains D1 {hh['g_d1']:.3f} "
                    f"[{hh['g_d1_range'][0]:.2f}-{hh['g_d1_range'][1]:.2f}], D2 {hh['g_d2']:.3f} "
                    f"[{hh['g_d2_range'][0]:.2f}-{hh['g_d2_range'][1]:.2f}]; running rate D1 {hh['ravg_d1']:.2f} / "
                    f"D2 {hh['ravg_d2']:.2f} Hz (targets {homeo.target['msn_d1']} / {homeo.target['msn_d2']}, {a.homeo_target})")
    if learner:
        tail.append("weights w/w0 from sensory column -> channel (D1, D2): " +
                    ", ".join(f"{k} {v:.2f}" for k, v in res["weights"].items()))
    text = "\n".join(head + out + tail)
    print("\n".join(tail), flush=True)
    name = a.name or (f"learn_s{a.seed}" if a.learn else f"psy_c{a.contrast:g}_s{a.seed}")
    with open(os.path.join(RES, "bench", f"{name}.txt"), "w") as f:
        f.write(text + "\n")
    with open(os.path.join(RES, "bench", f"{name}.json"), "w") as f:
        json.dump(res, f)
    return res



# ------------------------------------------------------------------ gate map (PLAN step 2a)
GATE_ON, GATE_LEN, GATE_PERIOD = 1000.0, 400.0, 1000.0
GATE_BOTH = (20.0, 35.0)    # Hz, winner D1 with go cue + cortex (15-40 until 15 Nov 2026; tightened for margin)


def strip_knobs(args, names):
    out, skip = [], False
    for x in args:
        if skip:
            skip = False
            continue
        if x in names:
            skip = True
            continue
        out.append(x)
    return out


def gate(a):
    """D1 / D2 response to the go cue alone (cortex silent), to cortex alone at
    the rates of a stimulus period (no go cue), and to both together, each 400 ms,
    repeated in rotating order; rest = cortex at its resting rates, go-cue relay
    at 2.6 Hz (the 300 ms before each cortex epoch)."""
    from brain.regions.base import CONFIG, simulate, Region
    apply_knobs(a)
    scale = CONFIG.get("scale", 1.0)
    nn = lambda module, pop: int(round(CONFIG[module][pop] * scale))
    conds = ["go", "ctx", "both"]
    epochs = []
    for r in range(a.repeats):
        for k in range(3):
            epochs.append(conds[(k + r) % 3])
    stims = ["A" if (i // 1) % 2 == 0 else "B" for i in range(len(epochs))]
    ons = [GATE_ON + i * GATE_PERIOD for i in range(len(epochs))]
    tstop = ons[-1] + GATE_PERIOD
    bg = build_bg(a, tstop)
    rng = np.random.default_rng(a.seed + 5000)
    pops = make_pops(nn)
    R = RATES

    def fn_for(rest, stim_rate, silent_in_go=True, go_rate=None):
        ev = []
        for t0, cnd, st in zip(ons, epochs, stims):
            if cnd == "go":
                ev.append((t0 - 100.0, t0 + GATE_LEN, 0.0 if silent_in_go else rest))
            else:
                ev.append((t0, t0 + GATE_LEN, stim_rate(st) if go_rate is None or cnd == "ctx" else go_rate))
        def f(t):
            for x0, x1, r in ev:
                if x0 <= t < x1:
                    return r
            return rest
        return f

    def trains(pop, fn_i):
        return [Region.modulated_times(rng, fn_i(i), 0, tstop) for i in range(pop.n)]

    for key, rk in ((("motor_cortex", "l5"), "motor_l5"), (("prefrontal_cortex", "l5"), "prefrontal_l5"),
                    (("association_cortex", "l5"), "association_l5")):
        f = fn_for(R[rk], lambda st, r=R[rk]: r)
        pops[key].set_trains(trains(pops[key], lambda i, f=f: f))
    sens = pops[("sensory_cortex", "l5")]
    cols = np.array_split(np.arange(sens.n), 3)

    def sens_fn(i):
        col = 0 if i in cols[0] else 1 if i in cols[1] else 2
        if col == 2:                                   # go-cue column: rest during cortex alone, cue rate with the cue
            ev = []
            for t0, cnd, st in zip(ons, epochs, stims):
                if cnd == "go":
                    ev.append((t0 - 100.0, t0 + GATE_LEN, 0.0))
                elif cnd == "both":
                    ev.append((t0, t0 + GATE_LEN, R["sens_go_col_cue"]))
                else:
                    ev.append((t0, t0 + GATE_LEN, R["sens_go_col"]))
            def f(t):
                for x0, x1, r in ev:
                    if x0 <= t < x1:
                        return r
                return R["sens_rest"]
            return f
        return fn_for(R["sens_rest"], lambda st: R["sens_stim_col"] if (st == "A") == (col == 0) else R["sens_other_col"])

    sens.set_trains(trains(sens, sens_fn))
    relay = pops[("thalamus", "sensory_relay")]
    patch = set(np.array_split(np.arange(relay.n), 3)[2].tolist())
    cue = [(t0, t0 + GATE_LEN) for t0, cnd in zip(ons, epochs) if cnd in ("go", "both")]

    def relay_fn(t):
        for x0, x1 in cue:
            if x0 <= t < x1:
                return R["go_relay_cue"]
        return R["go_relay_rest"]

    relay.set_trains([Region.modulated_times(rng, relay_fn, 0, tstop) if i in patch else np.zeros(0) for i in range(relay.n)])
    wire_bg(bg, pops)
    dlines, shares = drive_table(bg, pops, cols, R)
    gens = list(pops.values())
    bg._queue_events = lambda: [g.queue(LOOKAHEAD) for g in gens]

    def feed(t):
        for g in gens:
            g.record(t)
            g.queue(t + LOOKAHEAD)

    t_wall = time.time()
    simulate([bg], tstop, show=False, threads=a.threads, name="bench_gate", callbacks=[feed])
    d1, d2, gpi = bg.pops["msn_d1"], bg.pops["msn_d2"], bg.pops["gpi"]
    ch = bg.channels
    per = {c: [] for c in conds}
    rest = []
    for t0, cnd, st in zip(ons, epochs, stims):
        r1 = d1.rates(t0, t0 + GATE_LEN)
        r2 = d2.rates(t0, t0 + GATE_LEN)
        g = gpi.rates(t0, t0 + GATE_LEN)
        per[cnd].append(dict(d1=[float(r1[ch[c]["msn_d1"]].mean()) for c in (0, 2)],
                             d2=float(r2.mean()), gpi=[float(g[ch[c]["gpi"]].mean()) for c in (0, 2)], stim=st))
        if cnd != "go":
            rest.append((float(d1.rates(t0 - 300.0, t0).mean()), float(d2.rates(t0 - 300.0, t0).mean()),
                         float(gpi.rates(t0 - 300.0, t0).mean())))
    res = dict(ctx_w=a.ctx_w, go_w=a.go_w, nmda=a.nmda, lateral=a.lateral, seed=a.seed, repeats=a.repeats,
               wall=time.time() - t_wall, rest=np.mean(rest, axis=0).tolist(), drive=dlines,
               shares={str(k): v for k, v in shares.items()})
    for cnd in conds:
        x = per[cnd]
        res[cnd] = dict(d1_max=float(np.mean([max(e["d1"]) for e in x])), d1_min=float(np.mean([min(e["d1"]) for e in x])),
                        d1_mean=float(np.mean([np.mean(e["d1"]) for e in x])), d2=float(np.mean([e["d2"] for e in x])),
                        gpi_min=float(np.mean([min(e["gpi"]) for e in x])), epochs=x)
    res["summary"] = (f"go {res['go']['d1_max']:.1f}  ctx {res['ctx']['d1_max']:.1f}  both {res['both']['d1_max']:.1f} Hz "
                      f"(winner D1); rest D1 {res['rest'][0]:.2f} D2 {res['rest'][1]:.2f}")
    print("\n".join(dlines))
    print(res["summary"], flush=True)
    name = a.name or f"gate_c{a.ctx_w:g}_g{a.go_w:g}"
    with open(os.path.join(RES, "bench", f"{name}.json"), "w") as f:
        json.dump(res, f)
    return res


def gate_ok(r):
    return (r["go"]["d1_max"] < 2 and r["ctx"]["d1_max"] < 2 and GATE_BOTH[0] <= r["both"]["d1_max"] <= GATE_BOTH[1]
            and r["rest"][0] < 2 and r["rest"][1] < 2)


def gate_table(a, res, cws, gws, scale):
    lines = [f"gate map  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  seed {a.seed}  {a.repeats} x 400 ms per condition",
             "model: " + knob_text(a).replace("cortex->MSN x" + str(1), "cortex->MSN x(grid)"),
             "cells: winner-channel D1 rate (Hz, the higher of channels 0 and 2) for  go cue alone (cortex silent) / "
             "cortex alone (stimulus-period rates) / both;  rest D1, D2 (Hz);  * = meets the gate criteria",
             f"criteria: go alone < 2, cortex alone < 2, both {GATE_BOTH[0]:g}-{GATE_BOTH[1]:g}, rest D1 and D2 < 2", ""]
    head = f"{'ctx \\ go':>9} " + " ".join(f"{g:>22g}" for g in gws)
    lines.append(head)
    for cw in cws:
        row, row2 = f"{cw:>9g} ", f"{'':>9} "
        for gw in gws:
            r = res.get(f"gate{a.tag}_c{cw:g}_g{gw:g}")
            if r is None:
                row += f"{'FAILED':>22}"
                row2 += f"{'':>22}"
                continue
            cell = f"{r['go']['d1_max']:.1f}/{r['ctx']['d1_max']:.1f}/{r['both']['d1_max']:.1f}{'*' if gate_ok(r) else ' '}"
            row += f"{cell:>22}"
            row2 += f"{'rest ' + format(r['rest'][0], '.2f') + ', ' + format(r['rest'][1], '.2f'):>22}"
        lines += [row, row2]
    lines.append("")
    lines.append("loser-channel D1 in 'both' (Hz) and the lower GPi in 'both' (Hz):")
    for cw in cws:
        row = f"{cw:>9g} "
        for gw in gws:
            r = res.get(f"gate{a.tag}_c{cw:g}_g{gw:g}")
            row += f"{(format(r['both']['d1_min'], '.1f') + ' / ' + format(r['both']['gpi_min'], '.0f')) if r else '':>22}"
        lines.append(row)
    return lines

# ------------------------------------------------------------------ drivers (one process per session)
STALL_S = 600                   # watchdog: seconds without a new log line before a session counts as hung
                                # (sessions print every trial; a gate session prints only at its end: 1800)


def run_many(jobs, threads_each, label, parallel, stall_s=None):
    """Run sessions as subprocesses, `parallel` at a time; returns their result dicts."""
    os.makedirs(os.path.join(RES, "bench"), exist_ok=True)
    procs, results, todo = [], {}, list(jobs)
    tty = sys.stdout.isatty()
    bar = progress.ProgressBar(len(todo), label=label)
    done = 0
    retried, argmap = set(), dict(jobs)
    stall_s = stall_s or STALL_S
    while todo or procs:
        while todo and len(procs) < parallel:
            name, args = todo.pop(0)
            log = open(os.path.join(RES, "bench", f"{name}.log"), "w")
            cmd = [sys.executable, os.path.abspath(__file__), "--name", name, "--threads", str(threads_each),
                   "--scale", os.environ["BRAIN_SCALE"]] + args
            procs.append((name, subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT), log))
        time.sleep(2)
        for item in list(procs):
            name, p, log = item
            # watchdog: a session whose log has not grown for STALL_S is hung (NEURON thread deadlock, seen
            # 15 Nov 2026 at 0% CPU for 3.6 h): kill it and re-run it once
            if p.poll() is None and time.time() - os.path.getmtime(log.name) > stall_s:
                p.kill()
                p.wait()
                log.close()
                procs.remove(item)
                note = (f"{time.strftime('%Y-%m-%d %H:%M')}  {name}: no log line for {stall_s // 60} min, killed"
                        + ("; re-running once" if name not in retried else "; already re-run once, given up"))
                with open(os.path.join(RES, "bench", "watchdog.log"), "a") as f:
                    f.write(note + "\n")
                if tty:
                    sys.stdout.write("\r\033[K")
                print("  watchdog: " + note, flush=True)
                if name not in retried:
                    retried.add(name)
                    todo.insert(0, (name, argmap[name]))
                else:
                    done += 1
                continue
            if p.poll() is not None:
                log.close()
                procs.remove(item)
                done += 1
                js = os.path.join(RES, "bench", f"{name}.json")
                if p.returncode == 0 and os.path.exists(js):
                    results[name] = json.load(open(js))
                    r = results[name]
                    msg = (f"{name}: right {r['right']}, wrong {r['wrong']}, none {r['none']} ({r['s_per_trial']:.1f} s/trial)"
                           if "right" in r else f"{name}: " + r.get("summary", "done"))
                else:
                    msg = f"{name}: FAILED (exit {p.returncode}), see results/bench/{name}.log"
                if tty:
                    sys.stdout.write("\r\033[K")
                print("  " + msg, flush=True)
        bar.update(done, info=f"{len(procs)} running")
    bar.close()
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0, help="model scale (1.0 = ~11k cells; 4.363 = 50k)")
    ap.add_argument("--psychometric", action="store_true")
    ap.add_argument("--learning", action="store_true")
    ap.add_argument("--contrasts", default="0,0.1,0.2,0.4,0.8")
    ap.add_argument("--seeds", default="1,2,3")
    ap.add_argument("--contrast", type=float, default=0.0)
    ap.add_argument("--learn", action="store_true", help="(one session) learning and reward on")
    ap.add_argument("--trials", type=int, default=None, help="default 40 (psychometric) / 120 (learning)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--gpi-frac", type=float, default=0.6)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--parallel", type=int, default=5, help="sessions at once (drivers)")
    ap.add_argument("--name", default=None)
    ap.add_argument("--tag", default="", help="suffix for the summary file (drivers)")
    # model / input overrides (default: the model's own values)
    ap.add_argument("--ctx-w", type=float, default=None, help="cortex -> D1/D2 weight factor (basal_ganglia.CTX_MSN_SCALE)")
    ap.add_argument("--go-w", type=float, default=None, help="go-cue (thalamostriatal) weight factor (basal_ganglia.TS_SCALE)")
    ap.add_argument("--nmda", type=float, default=None, help="cortex -> MSN NMDA:AMPA ratio (basal_ganglia.NMDA_RATIO)")
    ap.add_argument("--lateral", type=float, default=None, help="D1 -> D1 lateral inhibition factor")
    ap.add_argument("--stim-hz", type=float, default=None, help="stimulus column rate in sensory L5 (default 9 Hz)")
    ap.add_argument("--iti", type=float, default=None, help="inter-trial interval, ms (psychometric default 400)")
    ap.add_argument("--elig", default=None, choices=["covariance", "pairing"], help="eligibility rule (plasticity.RULE)")
    ap.add_argument("--replay", default=None, help="probe_decision.py --record file: the brain's recorded striatal "
                    "input replaces the generated trains (sessions; open loop)")
    ap.add_argument("--surrogate", default=None, help="with --replay: comma list of sources (motor, prefrontal, "
                    "association, sensory, relay, all) replaced by rate-matched surrogates: each cell's spike count per "
                    "epoch kept, the times redrawn uniformly within the epoch (synchrony destroyed)")
    ap.add_argument("--sens-share", type=float, default=None, help="relative share of the sensory L5 -> action-channel "
                    "pathways in each MSN's shared cortical fan-in (default 1 = equal with motor and prefrontal; "
                    "4 = 2/3 of the synapses from sensory L5)")
    ap.add_argument("--cortex-gain", type=float, default=None, help="with --replay: robustness test (review 23:35): "
                    "every cortical source thinned to this fraction of its spikes (< 1), or given extra spikes as "
                    "copies of its own, jittered by up to 2 ms (> 1); the go-cue relay is left as recorded")
    ap.add_argument("--allow-dirty", action="store_true", help="drivers: run with uncommitted model changes (smoke only)")
    ap.add_argument("--homeo", default=None, choices=["on", "off"], help="homeostatic scaling of the action-channel "
                    "MSNs' cortical input (plasticity.HomeostaticScaling)")
    ap.add_argument("--homeo-settle", type=int, default=None, help="with --homeo on: up to this many settling trials first "
                    "(go cue, no reward, no learning, not scored; ends early once the gains are steady). Default 40")
    ap.add_argument("--homeo-mini", default="on", choices=["on", "off"], help="settle in mini-trials (1000 ms cycle, "
                    "short-cycle targets) or in full trials (check: same gains within 5%%)")
    ap.add_argument("--homeo-target", default="cycle", choices=["cycle", "window"], help="homeostasis steers the "
                    "whole-cycle mean rate (default) or the response-window rate (go cue .. +400 ms)")
    ap.add_argument("--homeo-g0", default=None, help="with --homeo on: starting gains (.npz with msn_d1, msn_d2), e.g. a "
                    "settled session's <name>_gains.npz")
    ap.add_argument("--fs-w", type=float, default=None, help="cortex -> striatal FS weight (model 0.001 uS)")
    ap.add_argument("--fs-msn", type=float, default=None, help="FS -> D1/D2 weight (model 0.002 uS)")
    ap.add_argument("--sens-from", default=None, help="probe_sensory.py json: measured sensory L5 rates per epoch")
    ap.add_argument("--a-cov", type=float, default=None, help="covariance eligibility scale (plasticity.A_COV, 0.04)")
    ap.add_argument("--wrong-r", type=float, default=None, help="outcome r of a wrong action (world.OUTCOME; before 13 Nov: 0)")
    ap.add_argument("--none-feedback", default=None, choices=["on", "off"],
                    help="off: a no-action trial gives no dopamine change and no value update (world.NONE_FEEDBACK)")
    ap.add_argument("--impose", default=None, help="saved weight ratios (.npz from --save-weights) to impose")
    ap.add_argument("--sens-only", action="store_true", help="with --impose: only the sensory -> MSN weights")
    ap.add_argument("--save-weights", default=None, help="save learned weight ratios here (.npz)")
    ap.add_argument("--early-stop", action=argparse.BooleanOptionalAction, default=True,
                    help="learning: stop a session once its pass/fail is certain (after >= 80 trials), and the other "
                         "seeds of a condition once one has certainly failed (PLAN, operating rules)")
    ap.add_argument("--stop-file", default=None, help="(one session) shared file marking a certain fail in this condition")
    ap.add_argument("--gate", action="store_true", help="(one session) gate-map protocol at the given --ctx-w / --go-w")
    ap.add_argument("--gate-map", action="store_true", help="the gate map: grid of --ctx-ws x --go-ws")
    ap.add_argument("--ctx-ws", default="1,1.5,2,3,4,6")
    ap.add_argument("--go-ws", default="0.05,0.1,0.2,0.35,0.5,1")
    ap.add_argument("--repeats", type=int, default=3, help="gate protocol: repeats of each condition")
    a = ap.parse_args()
    for k in ("impose", "save_weights"):       # paths are given from the repo root (the script runs in brain/)
        v = getattr(a, k)
        if v and not os.path.isabs(v):
            setattr(a, k, os.path.abspath(os.path.join(ROOT, v)))
    os.makedirs(os.path.join(RES, "bench"), exist_ok=True)
    from brain.regions.base import CONFIG
    scale = CONFIG.get("scale", 1.0)
    cores = os.cpu_count() or 10

    if a.psychometric or a.learning or a.gate_map:      # drivers: manifest and guard (PLAN, failure mitigation)
        from brain import runguard
        runguard.check(a, outputs=[os.path.join(RES, "bench", "x")], allow_dirty=a.allow_dirty,
                       log_path=os.path.join(RES, "manifests.log"))
    if a.psychometric:
        n = a.trials or 40
        cs = [float(x) for x in a.contrasts.split(",")]
        if a.iti is None:
            a.iti = 400.0           # no reward to deliver: a shorter inter-trial interval
        extra = knob_args(a) + (["--impose", a.impose] if a.impose else []) + (["--sens-only"] if a.sens_only else [])
        jobs = [(f"psy{a.tag}_c{c:g}_s{a.seed}", ["--contrast", str(c), "--trials", str(n), "--seed", str(a.seed),
                                                 "--gpi-frac", str(a.gpi_frac)] + extra) for c in cs]
        par = min(a.parallel, len(jobs))
        res = run_many(jobs, a.threads or max(1, cores // par), "psychometric", par)
        apply_knobs(a)
        lines = [f"psychometric curve  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  seed {a.seed}  {n} trials per point  "
                 f"gpi_frac {a.gpi_frac:g}  (Wilson 95% intervals)",
                 "model: " + knob_text(a) + (f"; imposed weights {a.impose}{' (sensory only)' if a.sens_only else ''}"
                                             if a.impose else ""),
                 f"{'c':>5}  {'P(right)':<24} {'P(wrong)':<24} {'P(none)':<24} rest D1 / D2 / GPi"]
        for c in cs:
            r = res.get(f"psy{a.tag}_c{c:g}_s{a.seed}")
            if r is None:
                lines.append(f"{c:5.2f}  FAILED")
                continue
            N = r["trials"]
            lines.append(f"{c:5.2f}  {pct(r['right'], N):<24} {pct(r['wrong'], N):<24} {pct(r['none'], N):<24} "
                         f"{r['rest_d1']:.2f} / {r['rest_d2']:.2f} / {r['rest_gpi']:.0f} Hz")
            v, st = r["verdicts"], r["stimuli"]
            act = lambda x, S: sum(1 for vv, ss in zip(v, st) if ss == S and
                                   ((vv == "right") == (x == (1 if S == "A" else 2))) and vv != "none")
            nact = [sum(1 for vv, ss in zip(v, st) if vv != "none" and ((vv == "right") == (ss == S)))
                    for S in ("A", "B")]      # action 1 = right on A / wrong on B; action 2 the reverse
            prem = sum(r.get("premature", []))
            lines.append(f"       action 1 {pct(nact[0], N)}, action 2 {pct(nact[1], N)};  premature (GPi < {a.gpi_frac:g}x "
                         f"pre-stimulus during the stimulus-only period) {pct(prem, N)}")
            lines.append(f"       by stimulus: A -> action 1 {act(1, 'A')}, action 2 {act(2, 'A')}, none "
                         f"{sum(1 for vv, ss in zip(v, st) if ss == 'A' and vv == 'none')};  "
                         f"B -> action 1 {act(1, 'B')}, action 2 {act(2, 'B')}, none "
                         f"{sum(1 for vv, ss in zip(v, st) if ss == 'B' and vv == 'none')}")
        out = os.path.join(RES, f"bench_psychometric{a.tag}.txt")
    elif a.learning:
        n = a.trials or 120
        seeds = [int(x) for x in a.seeds.split(",")]
        stop_file = os.path.join(RES, "bench", f"learn{a.tag}.stop")
        if os.path.exists(stop_file):
            os.remove(stop_file)
        es = ["--early-stop", "--stop-file", stop_file] if a.early_stop else ["--no-early-stop"]
        jobs = [(f"learn{a.tag}_s{s}", ["--learn", "--trials", str(n), "--seed", str(s), "--gpi-frac", str(a.gpi_frac)] + es + [
                                        "--save-weights", os.path.join(RES, "bench", f"learn{a.tag}_s{s}_weights.npz")]
                 + knob_args(a)) for s in seeds]
        par = min(a.parallel, len(jobs))
        res = run_many(jobs, a.threads or max(1, cores // par), "learning", par)
        apply_knobs(a)
        lines = [f"learning curves  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  {n} trials from naive weights  "
                 f"gpi_frac {a.gpi_frac:g}", "model: " + knob_text(a), "right / wrong / none per 20-trial block:"]
        for s in seeds:
            r = res.get(f"learn{a.tag}_s{s}")
            if r is None:
                lines.append(f"  seed {s}: FAILED")
                continue
            v = r["verdicts"]
            blocks = [v[i:i + 20] for i in range(0, len(v), 20)]
            lines.append(f"  seed {s}: " + "  ".join(f"{b.count('right')}/{b.count('wrong')}/{b.count('none')}" for b in blocks))
            half = r.get("n_plan", len(v)) // 2
            lines.append(f"          first half right {pct(v[:half].count('right'), half)}, "
                         f"second half right {pct(v[half:].count('right'), len(v) - half)}"
                         + (f"  [{r['stopped']}]" if r.get("stopped") else
                            f"  [{r['certain']}]" if r.get("certain") else "")
                         + (f"  verdict {r['verdict']}" if r.get("verdict") else ""))
            dw, dd = r.get("d2_win", []), r.get("d2_w", [])
            if dw:
                lines.append("          per block: none / D2 rate in window (Hz) / mean D2 w/w0 ch0, ch2 at block end:  " +
                             "  ".join(f"{v[i:i + 20].count('none')} / {np.mean(dw[i:i + 20]):.1f} / "
                                       + (f"{dd[min(i + 19, len(dd) - 1)][0]:.2f}, {dd[min(i + 19, len(dd) - 1)][1]:.2f}" if dd else "-")
                                       for i in range(0, len(v), 20)))
            lines.append("          weights w/w0 (column -> channel.D1/D2): " +
                         ", ".join(f"{k} {x:.2f}" for k, x in r["weights"].items()))
        out = os.path.join(RES, f"bench_learning{a.tag}.txt")
    elif a.gate_map:
        cws = [float(x) for x in a.ctx_ws.split(",")]
        gws = [float(x) for x in a.go_ws.split(",")]
        base = [x for x in knob_args(a) if True]
        jobs = [(f"gate{a.tag}_c{cw:g}_g{gw:g}", ["--gate", "--ctx-w", str(cw), "--go-w", str(gw), "--seed", str(a.seed),
                                                 "--repeats", str(a.repeats)] + strip_knobs(knob_args(a), ("--ctx-w", "--go-w")))
                for cw in cws for gw in gws]
        par = min(a.parallel, len(jobs))
        res = run_many(jobs, a.threads or max(1, cores // par), "gate map", par, stall_s=1800)   # one simulate call, prints at the end
        apply_knobs(a)
        lines = gate_table(a, res, cws, gws, scale)
        out = os.path.join(RES, f"bench_gatemap{a.tag}.txt")
    elif a.gate:
        gate(a)
        return
    else:
        if a.trials is None:
            a.trials = 40
        session(a)
        return
    print("\n" + "\n".join(lines))
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"summary: {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
