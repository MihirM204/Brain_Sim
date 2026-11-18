"""
Phase 5: the behaviour runs. The brain is given a world (world.py) and
learns a delayed two-choice task from reward (plasticity.py).

    python brain/run_task.py --trials 4 --no-learning       # does the world work: stimuli, go cue, actions, dopamine
    python brain/run_task.py --trials 60                    # training run (one hemisphere + brainstem)
    python brain/run_task.py --trials 60 --delay 1000       # with a 1 s delay (working memory)

Writes brain/results/task_<name>.png / .txt.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
# The scale is set here, before any brain module reads config.json: --scale (default 1.0), never the environment
# alone, so a missing BRAIN_SCALE cannot put a run at 4.363 (review 15 Nov 2026)
_sc = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--scale" or x.startswith("--scale=")), None)
os.environ["BRAIN_SCALE"] = str(float(_sc or 1.0))

_dt = next((x.split("=", 1)[1] if "=" in x else (sys.argv[i + 1] if i + 1 < len(sys.argv) else None)
            for i, x in enumerate(sys.argv) if x == "--dt" or x.startswith("--dt=")), None)
if _dt:
    os.environ["BRAIN_DT"] = str(float(_dt))

import progress  # noqa: E402,F401
import numpy as np  # noqa: E402
from neuron import h  # noqa: E402

if not hasattr(h, "hh2"):
    raise SystemExit("Mechanisms not compiled: run `nrnivmodl mod` inside the brain folder first.")

from brain import live  # noqa: E402
from brain.assembly import Brain  # noqa: E402
from brain.report import report  # noqa: E402
from brain.testing import Test, Result  # noqa: E402
from brain.world import Task  # noqa: E402

MODULES_ONE_SIDE = ["brainstem", "cerebellum", "thalamus", "basal_ganglia", "hippocampus",
                    "sensory_cortex", "association_cortex", "prefrontal_cortex", "motor_cortex"]
MODULES_REDUCED = ["brainstem", "thalamus", "basal_ganglia", "sensory_cortex", "motor_cortex"]   # PLAN S-B


def decode(pop, trials, t_len=300.0, columns=3):
    """Leave-one-out nearest-centroid decoding of the stimulus from a
    population's rates during the stimulus. The map is topographic, so a
    downstream reader sees column-pooled activity: rates are averaged within
    each cortical column before decoding (single-cell vectors with only a
    few training trials are mostly noise)."""
    X = np.array([[c.mean() for c in np.array_split(np.asarray(pop.rates(tr.t0, tr.t0 + t_len)), columns)]
                  for tr in trials])
    y = np.array([tr.stimulus for tr in trials])
    hits = 0
    for i in range(len(trials)):
        m = np.arange(len(trials)) != i
        cents = {s: X[m][y[m] == s].mean(axis=0) for s in set(y[m])}
        pred = min(cents, key=lambda s: np.linalg.norm(X[i] - cents[s]))
        hits += pred == y[i]
    return 100.0 * hits / len(trials)


class _Done:
    """A trial already run before a resume (only what scoring needs)."""
    def __init__(self, index, stimulus, correct, action):
        self.index, self.stimulus, self.correct, self.action = index, stimulus, correct, action


def _save_checkpoint(path, task, learner, homeo, prior):
    """After every trial (PLAN, failure mitigation): the trial outcomes so far, the learned weights and their
    baselines, the value table and the homeostatic gains. Written atomically (temp file, then rename)."""
    done = prior + [x for x in task.trials if x.action is not None]
    z = dict(k=len(done), stimuli=np.array([x.stimulus for x in done]), actions=np.array([x.action for x in done]),
             value_keys=np.array(list(task.value.keys())), value_vals=np.array(list(task.value.values()), float))
    if learner is not None:
        z["w"] = np.array([nc.weight[0] for nc in learner.ncs])
        z["base"] = learner.base
        z["tonic"] = learner.tonic
    if homeo is not None:
        z["g_d1"], z["g_d2"] = homeo.g["msn_d1"], homeo.g["msn_d2"]
    tmp = path + ".tmp.npz"
    np.savez(tmp, **z)
    os.replace(tmp, path)


def run(args):
    full = Task(n_trials=args.trials, delay=args.delay, seed=args.seed)     # the planned sequence
    ck = None
    if args.resume and args.checkpoint and os.path.exists(args.checkpoint):
        ck = np.load(args.checkpoint, allow_pickle=False)
    k0 = int(ck["k"]) if ck is not None else 0
    seq = "".join(t.stimulus for t in full.trials)
    if ck is not None and "".join(str(x) for x in ck["stimuli"]) != seq[:k0]:
        raise SystemExit("resume: the checkpoint's stimulus sequence does not match this run's (seed / trials?)")
    task = Task(n_trials=args.trials - k0, delay=args.delay, seed=args.seed, stimuli=seq[k0:]) if k0 else full
    prior = [_Done(i, str(st), 1 if str(st) == "A" else 2, int(ac)) for i, (st, ac) in
             enumerate(zip(ck["stimuli"], ck["actions"]))] if ck is not None else []
    if k0:
        for x in task.trials:
            x.index += k0
        task.value = {str(kk): float(v) for kk, v in zip(ck["value_keys"], ck["value_vals"])}
        print(f"resuming after trial {k0} from {args.checkpoint}", flush=True)
    sides = ("L", "R") if args.both else ("L",)
    print(f"world: {args.trials} trials, delay {args.delay:.0f} ms, {task.tstop / 1000:.1f} s of simulated time", flush=True)
    print("building the brain ... (about a minute)", flush=True)
    modules = MODULES_REDUCED if args.modules == "reduced" else MODULES_ONE_SIDE if args.modules == "full" \
        else args.modules.split(",")
    print(f"modules: {', '.join(modules)}", flush=True)
    b = Brain(modules=modules, sides=sides, tstop=task.tstop, threads=args.threads,
              sensory_trains=task.sensory_trains(), sensory_groups=task.sensory_groups(), seed=args.seed)
    task.attach(b)
    learner = None
    if not args.no_learning:
        from brain.plasticity import CorticostriatalLearning
        learner = CorticostriatalLearning(b, side="L")
    if args.load_ckpt:            # impose a run's learned weights (learning off unless asked); wiring checked
        from brain.plasticity import CorticostriatalLearning
        lw = learner or CorticostriatalLearning(b, side="L")
        zc = np.load(args.load_ckpt if os.path.isabs(args.load_ckpt) else os.path.join(os.path.dirname(HERE), args.load_ckpt))
        if len(zc["w"]) != lw.n or not np.allclose(zc["base"], lw.w0, rtol=1e-9, atol=0):
            raise SystemExit("--load-ckpt: synapses or starting weights differ from this build (use the run's --seed)")
        for nc_, w_ in zip(lw.ncs, zc["w"]):
            nc_.weight[0] = float(w_)
        print(f"learned weights loaded from {args.load_ckpt} (after trial {int(zc['k'])}) on {lw.n} synapses", flush=True)
    homeo = None
    if args.homeo == "on":
        from brain.plasticity import HomeostaticScaling
        g0 = None
        if args.homeo_g0:
            zg = np.load(args.homeo_g0 if os.path.isabs(args.homeo_g0) else os.path.join(os.path.dirname(HERE), args.homeo_g0))
            g0 = {"msn_d1": zg["msn_d1"], "msn_d2": zg["msn_d2"]}
        homeo = HomeostaticScaling(b.region("L", "basal_ganglia"), learner, g_init=g0)
        if args.settle_only:          # settling in the brain: fast rates, cycle target, no reward, no learning
            from brain import plasticity as _pl
            homeo.params = dict(_pl.HOMEO_SETTLE)
    if ck is not None:
        if homeo is not None and "g_d1" in ck:
            homeo._apply("msn_d1", np.asarray(ck["g_d1"], float))
            homeo._apply("msn_d2", np.asarray(ck["g_d2"], float))
        if learner is not None and "w" in ck:
            for nc, w_ in zip(learner.ncs, ck["w"]):
                nc.weight[0] = float(w_)
            learner.base = np.asarray(ck["base"], float).copy()
            learner.tonic = float(ck["tonic"])
    print(b.describe().split("\n")[0], flush=True)
    bs = b.region("M", "brainstem")
    da = bs.mods["dopamine"]
    lines = []
    t_wall = time.time()
    bar = progress.ProgressBar(task.tstop, label="task")
    tty = sys.stdout.isatty()

    def say(line):                      # print a line above the progress bar
        if tty:
            sys.stdout.write("\r\033[K")
        print("  " + line, flush=True)

    def show(t):                        # called every 10 ms of simulated time
        tr = next((x for x in task.trials if x.t0 - 1000.0 <= t < x.t_end), None)
        if tr is None:
            phase = "settling" if t < task.trials[0].t0 else "ending"
        else:
            n = len(task.trials)
            step = ("waiting" if t < tr.t0 else "stimulus " + tr.stimulus if t < tr.t_stim_off else
                    "delay" if t < tr.t_go else "go cue" if t < tr.t_go + 100.0 else
                    "response" if t < tr.t_resp_end else "outcome")
            phase = f"trial {tr.index + 1}/{n} {step}"
        sc = task.score([x for x in task.trials if x.action is not None])
        info = f"{sc['correct']}/{sc['n']} correct, dopamine {da.level:.2f}" if sc["n"] else f"dopamine {da.level:.2f}"
        bar.update(t, phase=phase, info=info)
        if tr is None:
            live.note(f"{phase}  |  {info}")
        else:
            live.note(f"trial {tr.index + 1}/{len(task.trials)}  stimulus {tr.stimulus} (wants {tr.correct})  "
                      f"{step}  |  {info}")

    callbacks = [show] + ([learner.step] if learner else [])
    live.reset_learning()
    if learner:                         # learned D1 weights, stimulus column -> action channel (viewer panel)
        l5s = b.region("L", "sensory_cortex").pops["l5"]
        cols = np.array_split(np.arange(l5s.n), 3)
        chans = b.region("L", "basal_ganglia").channels
        groups = [{"d1": chans[c]["msn_d1"], "d2": chans[c]["msn_d2"]} for c in (0, 2)]

    def d1_map():
        m = learner.mapping(l5s, cols[:2], groups)
        return {"A1": m[(0, 0, "d1")], "A2": m[(0, 1, "d1")], "B1": m[(1, 0, "d1")], "B2": m[(1, 1, "d1")]}
    # settle, then trial by trial: run to the end of the response window, read the action, reward
    first = True
    n_plan, task.stopped, task.certain, task.verdict = args.trials, None, None, None
    task.prior = prior
    winners, prev_end = [], 0.0
    for tr in task.trials:
        b.run(tr.t_resp_end, show=False, t_start=None if first else True, callbacks=callbacks)
        first = False
        action = task.read_action(b, tr)
        amp = 0.0 if args.settle_only else task.reward(b, tr, action)
        r0, r1, b0, b1 = tr.rates
        d10, d12, g0, g2, m0, m1 = task.choice_trace(b, tr)
        n1w, n1g, n1r = task.nonmotor_trace(b, tr)
        winners.append(max(d10, d12))
        if homeo is not None:
            h_ = homeo.update(max(prev_end, tr.t_resp_end - (tr.t_end - tr.t0)), tr.t_resp_end)
            say(f"homeostasis: D1 {h_['msn_d1'][0]:.2f} Hz (avg {h_['msn_d1'][1]:.2f}) g {h_['msn_d1'][2]:.3f}, "
                f"D2 {h_['msn_d2'][0]:.2f} Hz (avg {h_['msn_d2'][1]:.2f}) g {h_['msn_d2'][2]:.3f}")
            if args.settle_only:
                gp = os.path.join(HERE, "results", "ckpt", f"{args.name or 'settle'}_gains.npz")
                os.makedirs(os.path.dirname(gp), exist_ok=True)
                np.savez(gp, msn_d1=homeo.g["msn_d1"], msn_d2=homeo.g["msn_d2"])     # after every trial
        prev_end = tr.t_resp_end
        verdict = "no action" if action == 0 else ("correct" if action == tr.correct else "wrong")
        line = (f"trial {tr.index + 1:2d}  stimulus {tr.stimulus} (wants {tr.correct})  action {action}  {verdict:<9}  "
                f"D1 {d10:.0f}/{d12:.0f} (non-motor {n1w:.0f}, rest {n1r:.1f}) GPi {g0:.0f}/{g2:.0f} (non-motor {n1g:.0f}) "
                f"relay {m0:.1f}/{m1:.1f} motor {r0:.1f}/{r1:.1f} Hz  "
                f"outcome {amp:+.2f} nA  dopamine {da.level:.2f}  [{(time.time() - t_wall) / 60:.0f} min]")
        lines.append(line)
        say(line)
        done = prior + [x for x in task.trials if x.action is not None]
        live.learning(["none" if x.action == 0 else "good" if x.action == x.correct else "bad" for x in done],
                      d1_map() if learner else None, n_plan, da.level)
        if args.checkpoint and learner is not None:
            _save_checkpoint(args.checkpoint, task, learner, homeo, prior)
        n_done = len(done)
        # early warning (PLAN, failure mitigation): at trials 20 and 40, two leading signs together -> stop
        if learner and not args.no_early_warning and n_done in (20, 40):
            signs = []
            none_frac = sum(1 for x in done if x.action == 0) / n_done
            if none_frac > 0.4:
                signs.append(f"no action {100 * none_frac:.0f}% (> 40%)")
            if np.mean(winners) < 12.0:
                signs.append(f"winner D1 {np.mean(winners):.1f} Hz (< 12)")
            da_rate = float(np.mean(bs.pops["dopamine"].rates(max(0.0, tr.t_resp_end - 2000.0), tr.t_resp_end)))
            if da_rate < 1.5:
                signs.append(f"dopamine cells {da_rate:.1f} Hz (< 1.5)")
            hok, hlines = b.health_lines(max(500.0, tr.t_resp_end - 20000.0), tr.t_resp_end)
            if not hok:
                signs.append("out of range: " + ", ".join(ln.split()[1] for ln in hlines if ln.strip().startswith("OUT")))
            if n_done == 40:
                m_ = d1_map()
                if m_["A1"] - m_["A2"] < 0.1 and m_["B2"] - m_["B1"] < 0.1:
                    signs.append(f"no channel contrast (A1-A2 {m_['A1'] - m_['A2']:+.2f}, B2-B1 {m_['B2'] - m_['B1']:+.2f})")
            note = f"early warning at trial {n_done}: " + ("; ".join(signs) if signs else "none")
            say(note)
            lines.append(note)
            if len(signs) >= 2:
                task.verdict, task.certain = "fail", note + " -> stopped (two signs)"
                task.stopped = f"stopped at trial {n_done}: {task.certain}"
                say(task.stopped)
                lines.append(task.stopped)
                break
        # early stop: the exact rule of PLAN (operating rules 15 Nov; "Learning-run length" 16 Nov 2026): pass at 80
        # (trials 41-80 >= 30 correct and more than 1-40) or the original 120-trial criterion (world.Task.run_verdict)
        if learner and not args.no_early_stop and task.verdict is None:
            st, note = Task.run_verdict([x.action == x.correct for x in done], n_plan)
            if st:
                task.verdict, task.certain = st, note
                if n_done < n_plan:
                    task.stopped = f"stopped at trial {n_done}: {note}"
                    say(task.stopped)
                    lines.append(task.stopped)
                    break
    if task.stopped:
        task.trials = [x for x in task.trials if x.action is not None]
        task.tstop = task.trials[-1].t_end + 200.0
    b.run(task.tstop, show=False, t_start=True, callbacks=callbacks)
    task.all_trials = prior + task.trials
    sc = task.score(task.all_trials)
    bar.close(f"{len(task.all_trials)} trials, {sc['correct']} correct, {task.tstop / 1000:.1f} s simulated")
    return task, b, lines, learner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0, help="model scale (1.0 = ~11k cells; 4.363 = 50k)")
    ap.add_argument("--dt", type=float, default=None, help="time step, ms (default config.json 0.025)")
    ap.add_argument("--modules", default="full", help="full (one-sided brain), reduced (brainstem, thalamus, BG, "
                    "sensory and motor cortex: PLAN S-B), or a comma list")
    ap.add_argument("--no-early-stop", action="store_true", help="run every trial (default: stop once pass/fail is certain)")
    ap.add_argument("--no-early-warning", action="store_true", help="no check of the leading signs at trials 20 and 40")
    ap.add_argument("--checkpoint", default=None, help="checkpoint file, saved after every trial (default for learning "
                    "runs: brain/results/ckpt/<name>.npz); 'none' to switch off")
    ap.add_argument("--resume", action="store_true", help="continue from the checkpoint (crash or kill: lose one trial)")
    ap.add_argument("--homeo", default="off", choices=["on", "off"], help="homeostatic scaling of the action-channel "
                    "MSNs' cortical input (plasticity.HomeostaticScaling)")
    ap.add_argument("--homeo-g0", default=None, help="starting gains (.npz msn_d1, msn_d2), from a settled bench session")
    ap.add_argument("--load-ckpt", default=None, help="impose the learned weights of a checkpoint (with --no-learning: a "
                    "learned brain doing the task, outcomes and dopamine included)")
    ap.add_argument("--allow-dirty", action="store_true", help="run with uncommitted model changes (smoke tests only)")
    ap.add_argument("--settle-only", action="store_true", help="homeostatic settling in the brain: --trials N trials, "
                    "no reward, no learning, cycle target, fast rates; gains saved after every trial to "
                    "results/ckpt/<name>_gains.npz (then use --homeo-g0)")
    ap.add_argument("--parallel-loops", action="store_true", help="basal_ganglia.PARALLEL_LOOPS (motor and non-motor "
                    "loops as separate circuits)")
    ap.add_argument("--tc", type=float, default=None, help="motor relay -> motor cortex pathway scale (model 2.0)")
    ap.add_argument("--go-scale", type=float, default=None, help="basal_ganglia.TS_SCALE (model 0.2)")
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--both", action="store_true", help="both hemispheres (slower)")
    ap.add_argument("--no-learning", action="store_true")
    ap.add_argument("--no-figure", action="store_true")
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    if a.settle_only:
        a.homeo, a.no_learning = "on", True
    from brain.regions import basal_ganglia as _bgm
    from brain import connectome as _cn
    if a.parallel_loops:
        _bgm.PARALLEL_LOOPS = True
    if a.go_scale is not None:
        _bgm.TS_SCALE = a.go_scale
    if a.tc is not None:
        _cn.PATHWAYS = [p._replace(scale=a.tc) if (p.src_pop == "motor_relay" and p.dst_region == "motor_cortex") else p
                        for p in _cn.PATHWAYS]
    name = a.name or (f"world_check" if a.no_learning else f"learn_delay{a.delay:.0f}")
    if a.checkpoint == "none" or a.no_learning:
        a.checkpoint = None
    elif a.checkpoint is None:
        a.checkpoint = os.path.join(HERE, "results", "ckpt", f"{name}.npz")
    elif not os.path.isabs(a.checkpoint):
        a.checkpoint = os.path.join(os.path.dirname(HERE), a.checkpoint)
    from brain import runguard
    runguard.check(a, outputs=[os.path.join(HERE, "results", f"task_{name}.txt")] + ([a.checkpoint] if a.checkpoint else []),
                   allow_dirty=a.allow_dirty, log_path=os.path.join(HERE, "results", "manifests.log"))
    task, b, lines, learner = run(a)
    allt = task.all_trials
    sc = task.score(allt)
    half = a.trials // 2 if task.stopped else len(allt) // 2
    sc1, sc2 = task.score(allt[:half]), task.score(allt[half:])
    sens = b.region("L", "sensory_cortex").pops["l23"]
    dec = decode(sens, task.trials)
    results = []
    if a.no_learning:
        ok = dec >= 90 and sc["acted"] >= 0.5 * sc["n"]
        res = Result(ok, f"stimulus decodable from sensory L2/3 in {dec:.0f}% of trials (leave-one-out); "
                         f"acted in {sc['acted']}/{sc['n']} trials, {sc['pct']:.0f}% correct (chance 50%)", [])
        results.append((Test("the world works", lambda m: res, "stimuli decodable >= 90%; an action in >= half the trials"), res))
    else:
        ok = sc2["pct"] >= 75 and sc2["pct"] > sc1["pct"]
        if task.verdict:          # judged by the two-window rule (an early-stopped run is shorter than 120)
            ok = task.verdict.startswith("pass")
        if task.verdict == "pass80":
            sc1, sc2 = task.score(allt[:40]), task.score(allt[40:80])
        res = Result(ok, (f"[{task.certain}] " if task.certain else "") + f"first half {sc1['pct']:.0f}% correct, second half {sc2['pct']:.0f}% ({sc2['correct']}/{sc2['n']}); "
                         f"stimulus decodable from sensory L2/3 in {dec:.0f}%", [])
        results.append((Test("learns the mapping from reward", lambda m: res,
                             "trials 41-80 >= 30 correct and more than 1-40 (pass at 80), else trials 61-120 >= 45 and "
                             "more than 1-60 (two chances: slightly more lenient than the single 120-trial criterion)"), res))
    if learner is not None:
        # what was learned: sensory L5 column A / B -> D1 and D2 of motor channels 0 (action 1) and 2 (action 2)
        l5s = b.region("L", "sensory_cortex").pops["l5"]
        cols = np.array_split(np.arange(l5s.n), 3)
        chans = b.region("L", "basal_ganglia").channels
        mp = learner.mapping(l5s, cols[:2], [{"d1": chans[0]["msn_d1"], "d2": chans[0]["msn_d2"]},
                                             {"d1": chans[2]["msn_d1"], "d2": chans[2]["msn_d2"]}])
        wl = []
        for gi, stim in enumerate("AB"):
            wl.append(f"{stim} -> action 1: D1 {mp[(gi, 0, 'd1')]:.2f} D2 {mp[(gi, 0, 'd2')]:.2f} | "
                      f"action 2: D1 {mp[(gi, 1, 'd1')]:.2f} D2 {mp[(gi, 1, 'd2')]:.2f}")
        # the mapping is learned when, in the D1 ("go") weights, channel 1's cells listen more to A than
        # to B and channel 2's cells more to B than to A (each cell's total input is normalised, so this
        # within-cell contrast is where learning shows), and A thereby favours action 1 and B action 2
        bias_1 = mp[(0, 0, 'd1')] - mp[(1, 0, 'd1')]
        bias_2 = mp[(1, 1, 'd1')] - mp[(0, 1, 'd1')]
        bias_a = mp[(0, 0, 'd1')] - mp[(0, 1, 'd1')]
        bias_b = mp[(1, 1, 'd1')] - mp[(1, 0, 'd1')]
        res = Result(bias_1 > 0.05 and bias_2 > 0.05,
                     f"go-weight contrast: channel 1 A-B {bias_1:+.2f}, channel 2 B-A {bias_2:+.2f}; "
                     f"stimulus bias toward the rewarded action: A {bias_a:+.2f}, B {bias_b:+.2f} (w/w0); " + "; ".join(wl), [])
        results.append((Test("striatal weights encode the mapping", lambda m: res, "channel 1 prefers A and channel 2 prefers B by > 0.05 w/w0"), res))
        lines = lines + ["weights (w/w0):"] + ["  " + x for x in wl]
    # the reward signal must stay alive: dopamine cells still pacing at the end
    da_cells = b.region("M", "brainstem").pops["dopamine"]
    da_end = float(np.mean(da_cells.rates(task.tstop - 2000.0, task.tstop)))
    res = Result(da_end >= 1.5, f"dopamine cells fire {da_end:.1f} Hz over the last 2 s", [])
    results.append((Test("dopamine cells stay alive", lambda m: res, "still pacing >= 1.5 Hz at the end (no depolarisation block)"), res))
    # traces: dopamine level, motor L5 halves, sensory L2/3
    t, _, lv = b.region("M", "brainstem").mods["dopamine"].levels()
    l5, (h0, h1) = task.motor_halves(b)
    e, r = l5.rate_trace(0, task.tstop, 50.0)
    tt, ids = l5.spikes(0, task.tstop)
    traces = [("level:dopamine", t, lv),
              ("rate:motor L5 (all)", e, r),
              ("raster:motor L5 (first half = action 1, second = action 2)", tt, ids),
              ("rate:sensory L2/3", *sens.rate_trace(0, task.tstop, 50.0))]
    results[0][1].traces.extend(traces)
    for test, res in results:
        print(f"  [{'OK ' if res.passed else 'OUT'}] {test.name:<40} {res.detail}\n        expected: {test.expect}", flush=True)
    hc, hlines = b.health_lines(500, task.tstop)
    report(name, results, prefix="task", figure=not a.no_figure, extra_lines=["        trials:"] + ["          " + ln for ln in lines] + ["        health:"] + hlines)
    sys.exit(0 if all(r.passed for _, r in results) else 1)


if __name__ == "__main__":
    main()
