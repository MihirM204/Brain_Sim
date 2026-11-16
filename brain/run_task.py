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
PASS_CORRECT = 45            # of trials 61-120: the stage-5 pass (>= 75%), for the early stop
MIN_TRIALS_BEFORE_STOP = 80  # never stop a learning run earlier (the weight table needs the trials)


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


def run(args):
    task = Task(n_trials=args.trials, delay=args.delay, seed=args.seed)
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
    n_plan, task.stopped, task.certain = len(task.trials), None, None
    for tr in task.trials:
        b.run(tr.t_resp_end, show=False, t_start=None if first else True, callbacks=callbacks)
        first = False
        action = task.read_action(b, tr)
        amp = task.reward(b, tr, action)
        r0, r1, b0, b1 = tr.rates
        d10, d12, g0, g2, m0, m1 = task.choice_trace(b, tr)
        verdict = "no action" if action == 0 else ("correct" if action == tr.correct else "wrong")
        line = (f"trial {tr.index + 1:2d}  stimulus {tr.stimulus} (wants {tr.correct})  action {action}  {verdict:<9}  "
                f"D1 {d10:.0f}/{d12:.0f} GPi {g0:.0f}/{g2:.0f} relay {m0:.1f}/{m1:.1f} motor {r0:.1f}/{r1:.1f} Hz  "
                f"outcome {amp:+.2f} nA  dopamine {da.level:.2f}  [{(time.time() - t_wall) / 60:.0f} min]")
        lines.append(line)
        say(line)
        live.learning(["none" if x.action == 0 else "good" if x.action == x.correct else "bad"
                       for x in task.trials[:tr.index + 1]],
                      d1_map() if learner else None, len(task.trials), da.level)
        # early stop (PLAN, operating rules 15 Nov 2026), with the stage-5 pass: second half >= 45 of 60 correct
        # AND better than the first half (same number of trials, so: more correct)
        n_done, half = tr.index + 1, n_plan // 2
        if learner and not args.no_early_stop and n_plan == 2 * half and n_done > half:
            c1 = sum(1 for x in task.trials[:half] if x.action == x.correct)
            c2 = sum(1 for x in task.trials[half:n_done] if x.action == x.correct)
            left = n_plan - n_done
            if task.certain is None and c2 >= max(PASS_CORRECT, c1 + 1):
                task.certain = f"pass certain at trial {n_done} ({c2} correct of trials {half + 1}-{n_done}; first half {c1})"
            elif task.certain is None and (c2 + left < PASS_CORRECT or c2 + left <= c1):
                task.certain = f"fail certain at trial {n_done} ({c2} correct of trials {half + 1}-{n_done}; first half {c1})"
            if task.certain and MIN_TRIALS_BEFORE_STOP <= n_done < n_plan:
                task.stopped = f"stopped at trial {n_done}: {task.certain}"
                say(task.stopped)
                lines.append(task.stopped)
                break
    if task.stopped:
        task.trials = [x for x in task.trials if x.action is not None]
        task.tstop = task.trials[-1].t_end + 200.0
    b.run(task.tstop, show=False, t_start=True, callbacks=callbacks)
    sc = task.score()
    bar.close(f"{len(task.trials)} trials, {sc['correct']} correct, {task.tstop / 1000:.1f} s simulated")
    return task, b, lines, learner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0, help="model scale (1.0 = ~11k cells; 4.363 = 50k)")
    ap.add_argument("--modules", default="full", help="full (one-sided brain), reduced (brainstem, thalamus, BG, "
                    "sensory and motor cortex: PLAN S-B), or a comma list")
    ap.add_argument("--no-early-stop", action="store_true", help="run every trial (default: stop once pass/fail is certain)")
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--both", action="store_true", help="both hemispheres (slower)")
    ap.add_argument("--no-learning", action="store_true")
    ap.add_argument("--no-figure", action="store_true")
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    name = a.name or (f"world_check" if a.no_learning else f"learn_delay{a.delay:.0f}")
    task, b, lines, learner = run(a)
    sc = task.score()
    half = (a.trials if task.stopped else len(task.trials)) // 2
    sc1, sc2 = task.score(task.trials[:half]), task.score(task.trials[half:])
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
        if task.certain:          # judged by the full-run rule (an early-stopped second half is shorter)
            ok = task.certain.startswith("pass")
        res = Result(ok, (f"[{task.stopped}] " if task.stopped else "") + f"first half {sc1['pct']:.0f}% correct, second half {sc2['pct']:.0f}% ({sc2['correct']}/{sc2['n']}); "
                         f"stimulus decodable from sensory L2/3 in {dec:.0f}%", [])
        results.append((Test("learns the mapping from reward", lambda m: res, "second half >= 75% correct and better than the first"), res))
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
