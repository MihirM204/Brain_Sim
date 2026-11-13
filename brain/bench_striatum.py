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

import progress  # noqa: E402,F401
import numpy as np  # noqa: E402
from neuron import h  # noqa: E402

RES = os.path.join(HERE, "results")

# ---- measured input rates (Hz), full one-sided task brain (see docstring)
RATES = {
    "motor_l5": 11.1, "prefrontal_l5": 7.4, "association_l5": 7.0,
    "sens_rest": 6.0, "sens_stim_col": 9.0, "sens_other_col": 5.2, "sens_go_col": 5.7, "sens_go_col_cue": 9.0,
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


def connect_gen(bg, pre, post, k, w, delay, kind, target, pre_idx, post_idx, label, w_cv=0.3):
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
                             s["kind"], s["target"], pidx, s["post_idx"] if post_idx is None else post_idx, label)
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


def session(a):
    from brain import live
    from brain.regions import basal_ganglia as bgm
    from brain.regions.base import CONFIG, simulate
    from brain.world import Task, STIM_TRAINS
    from brain.assembly import _throttled

    scale = CONFIG.get("scale", 1.0)
    nn = lambda module, pop: int(round(CONFIG[module][pop] * scale))
    task = Task(n_trials=a.trials, delay=0.0, seed=a.seed)
    tstop = task.tstop
    bg = bgm.build(threads=a.threads, seed=a.seed, tstop=tstop, generated=False)
    bg.name, bg.side, bg.module = "L.basal_ganglia", "L", "basal_ganglia"
    rng = np.random.default_rng(a.seed + 5000)

    # source populations
    spec = {("motor_cortex", "l5"): nn("motor_cortex", "l5"), ("prefrontal_cortex", "l5"): nn("prefrontal_cortex", "l5"),
            ("association_cortex", "l5"): nn("association_cortex", "l5"), ("sensory_cortex", "l5"): nn("sensory_cortex", "l5"),
            ("thalamus", "sensory_relay"): nn("thalamus", "sensory_relay")}
    pops, gid0 = {}, 10_000_000
    for (reg, pop), n in spec.items():
        pops[(reg, pop)] = GenPop(f"L.{reg}", pop, n, gid0)
        gid0 += n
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
                ev.append((tr.t0, tr.t_stim_off, R["sens_stim_col"] if mine else R["sens_other_col"]))
        tr_s.append(train(piecewise(R["sens_rest"], ev)))
    sens.set_trains(tr_s)
    relay = pops[("thalamus", "sensory_relay")]
    go_patch = set(np.array_split(np.arange(relay.n), 3)[2].tolist())
    relay.set_trains([train(piecewise(R["go_relay_rest"], [(t0, t1, R["go_relay_cue"]) for t0, t1 in cue]))
                      if i in go_patch else np.zeros(0) for i in range(relay.n)])
    wiring = wire_bg(bg, pops)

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
        learner = CorticostriatalLearning(shim, side="L")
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
    d1, d2, fs, gpi = (bg.pops[k] for k in ("msn_d1", "msn_d2", "striatal_fs", "gpi"))
    ch = bg.channels
    out, rest = [], []
    t_wall = time.time()
    first = True
    for tr in task.trials:
        cur["tr"] = tr
        simulate([bg], tr.t_resp_end, show=False, threads=a.threads, name="bench_striatum",
                 callbacks=callbacks, t_start=None if first else True)
        first = False
        w0, w1 = tr.t_go, tr.t_resp_end
        g_base = gpi.rates(tr.t_go - 300.0, tr.t_go)
        g_win = gpi.rates(w0, w1)
        gb = [g_base[ch[c]["gpi"]].mean() for c in (0, 2)]
        gw = [g_win[ch[c]["gpi"]].mean() for c in (0, 2)]
        fall = [gb[k] - gw[k] for k in (0, 1)]
        k = int(np.argmax(fall))
        action = (1 if k == 0 else 2) if gw[k] < a.gpi_frac * gb[k] else 0
        tr.action = action
        verdict = "none" if action == 0 else ("right" if action == tr.correct else "wrong")
        score[verdict] += 1
        score["n"] += 1
        r1 = d1.rates(w0, w1)
        r2 = d2.rates(w0, w1)
        rf = fs.rates(w0, w1).mean()
        rest.append((d1.rates(tr.t0 - 300.0, tr.t0).mean(), d2.rates(tr.t0 - 300.0, tr.t0).mean(),
                     gpi.rates(tr.t0 - 300.0, tr.t0).mean()))
        amp = 0.0
        if a.learn:
            amp = task.reward(shim, tr, action)
            f = 1 + (DA_BURST_GAIN * amp if amp > 0 else DA_DIP_GAIN * amp)
            da_state["inst"].append((tr.t_resp_end, tr.t_resp_end + 300.0, max(0.0, f)))
        line = (f"trial {tr.index + 1:3d}  {tr.stimulus} (wants {tr.correct})  action {action}  {verdict:<5}  "
                f"D1 {r1[ch[0]['msn_d1']].mean():4.1f}/{r1[ch[2]['msn_d1']].mean():4.1f}  "
                f"D2 {r2[ch[0]['msn_d2']].mean():4.1f}/{r2[ch[2]['msn_d2']].mean():4.1f}  FS {rf:4.1f}  "
                f"GPi {gb[0]:3.0f}->{gw[0]:3.0f} / {gb[1]:3.0f}->{gw[1]:3.0f} Hz"
                + (f"  outcome {amp:+.2f} nA  da {shim.da.level:.2f}" if a.learn else "")
                + f"  [{time.time() - t_wall:4.0f} s]")
        out.append(line)
        print(line, flush=True)
    if a.learn:          # let the last outcome be learned
        simulate([bg], task.tstop, show=False, threads=a.threads, name="bench_striatum", callbacks=callbacks, t_start=True)
    wall = time.time() - t_wall

    rest = np.array(rest)
    res = dict(contrast=a.contrast, learn=a.learn, seed=a.seed, scale=scale, trials=len(task.trials),
               right=score["right"], wrong=score["wrong"], none=score["none"],
               rest_d1=float(rest[:, 0].mean()), rest_d2=float(rest[:, 1].mean()), rest_gpi=float(rest[:, 2].mean()),
               wall=wall, s_per_trial=wall / len(task.trials),
               verdicts=["none" if t.action == 0 else ("right" if t.action == t.correct else "wrong") for t in task.trials],
               stimuli="".join(t.stimulus for t in task.trials))
    if learner:
        A = list(cols[0]); B = list(cols[1])
        m = learner.mapping(sens, [A, B], [{"d1": ch[k]["msn_d1"], "d2": ch[k]["msn_d2"]} for k in (0, 2)])
        res["weights"] = {f"{'AB'[g]}->ch{[0, 2][c]}.{n}": v for (g, c, n), v in m.items()}
        res["weights_all"] = learner.summary()
    head = [f"bench_striatum  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  seed {a.seed}  contrast {a.contrast:g}  "
            f"learning {'on' if a.learn else 'off'}  gpi_frac {a.gpi_frac:g}  {len(task.trials)} trials",
            f"inputs (Hz): {json.dumps(RATES)}", "wiring:"] + wiring
    tail = [f"right {pct(score['right'], score['n'])}   wrong {pct(score['wrong'], score['n'])}   none {pct(score['none'], score['n'])}",
            f"rest (300 ms before each stimulus): D1 {res['rest_d1']:.2f} Hz, D2 {res['rest_d2']:.2f} Hz, GPi {res['rest_gpi']:.0f} Hz",
            f"wall {wall:.0f} s, {res['s_per_trial']:.1f} s per trial"]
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


# ------------------------------------------------------------------ drivers (one process per session)
def run_many(jobs, threads_each, label, parallel):
    """Run sessions as subprocesses, `parallel` at a time; returns their result dicts."""
    os.makedirs(os.path.join(RES, "bench"), exist_ok=True)
    procs, results, todo = [], {}, list(jobs)
    tty = sys.stdout.isatty()
    bar = progress.ProgressBar(len(todo), label=label)
    done = 0
    while todo or procs:
        while todo and len(procs) < parallel:
            name, args = todo.pop(0)
            log = open(os.path.join(RES, "bench", f"{name}.log"), "w")
            cmd = [sys.executable, os.path.abspath(__file__), "--name", name, "--threads", str(threads_each)] + args
            procs.append((name, subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT), log))
        time.sleep(2)
        for item in list(procs):
            name, p, log = item
            if p.poll() is not None:
                log.close()
                procs.remove(item)
                done += 1
                js = os.path.join(RES, "bench", f"{name}.json")
                if p.returncode == 0 and os.path.exists(js):
                    results[name] = json.load(open(js))
                    r = results[name]
                    msg = f"{name}: right {r['right']}, wrong {r['wrong']}, none {r['none']} ({r['s_per_trial']:.1f} s/trial)"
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
    a = ap.parse_args()
    os.makedirs(os.path.join(RES, "bench"), exist_ok=True)
    from brain.regions.base import CONFIG
    scale = CONFIG.get("scale", 1.0)
    cores = os.cpu_count() or 10

    if a.psychometric:
        n = a.trials or 40
        cs = [float(x) for x in a.contrasts.split(",")]
        jobs = [(f"psy{a.tag}_c{c:g}_s{a.seed}", ["--contrast", str(c), "--trials", str(n), "--seed", str(a.seed),
                                                 "--gpi-frac", str(a.gpi_frac)]) for c in cs]
        par = min(a.parallel, len(jobs))
        res = run_many(jobs, max(1, cores // par), "psychometric", par)
        lines = [f"psychometric curve  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  seed {a.seed}  {n} trials per point  "
                 f"gpi_frac {a.gpi_frac:g}  (Wilson 95% intervals)",
                 f"{'c':>5}  {'P(right)':<24} {'P(wrong)':<24} {'P(none)':<24} rest D1 / D2 / GPi"]
        for c in cs:
            r = res.get(f"psy{a.tag}_c{c:g}_s{a.seed}")
            if r is None:
                lines.append(f"{c:5.2f}  FAILED")
                continue
            N = r["trials"]
            lines.append(f"{c:5.2f}  {pct(r['right'], N):<24} {pct(r['wrong'], N):<24} {pct(r['none'], N):<24} "
                         f"{r['rest_d1']:.2f} / {r['rest_d2']:.2f} / {r['rest_gpi']:.0f} Hz")
        out = os.path.join(RES, f"bench_psychometric{a.tag}.txt")
    elif a.learning:
        n = a.trials or 120
        seeds = [int(x) for x in a.seeds.split(",")]
        jobs = [(f"learn{a.tag}_s{s}", ["--learn", "--trials", str(n), "--seed", str(s), "--gpi-frac", str(a.gpi_frac)])
                for s in seeds]
        par = min(a.parallel, len(jobs))
        res = run_many(jobs, max(1, cores // par), "learning", par)
        lines = [f"learning curves  {time.strftime('%Y-%m-%d %H:%M')}  scale {scale:g}  {n} trials from naive weights  "
                 f"gpi_frac {a.gpi_frac:g}", "right / wrong / none per 20-trial block:"]
        for s in seeds:
            r = res.get(f"learn{a.tag}_s{s}")
            if r is None:
                lines.append(f"  seed {s}: FAILED")
                continue
            v = r["verdicts"]
            blocks = [v[i:i + 20] for i in range(0, len(v), 20)]
            lines.append(f"  seed {s}: " + "  ".join(f"{b.count('right')}/{b.count('wrong')}/{b.count('none')}" for b in blocks))
            half = len(v) // 2
            lines.append(f"          first half right {pct(v[:half].count('right'), half)}, "
                         f"second half right {pct(v[half:].count('right'), len(v) - half)}")
            lines.append("          weights w/w0 (column -> channel.D1/D2): " +
                         ", ".join(f"{k} {x:.2f}" for k, x in r["weights"].items()))
        out = os.path.join(RES, f"bench_learning{a.tag}.txt")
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
