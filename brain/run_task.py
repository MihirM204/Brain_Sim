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

import progress  # noqa: E402,F401
import numpy as np  # noqa: E402
from neuron import h  # noqa: E402

if not hasattr(h, "hh2"):
    raise SystemExit("Mechanisms not compiled: run `nrnivmodl mod` inside the brain folder first.")

from brain.assembly import Brain  # noqa: E402
from brain.report import report  # noqa: E402
from brain.testing import Test, Result  # noqa: E402
from brain.world import Task  # noqa: E402

MODULES_ONE_SIDE = ["brainstem", "cerebellum", "thalamus", "basal_ganglia", "hippocampus",
                    "sensory_cortex", "association_cortex", "prefrontal_cortex", "motor_cortex"]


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
    b = Brain(modules=MODULES_ONE_SIDE, sides=sides, tstop=task.tstop, threads=args.threads,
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

    callbacks = [show] + ([learner.step] if learner else [])
    # settle, then trial by trial: run to the end of the response window, read the action, reward
    first = True
    for tr in task.trials:
        b.run(tr.t_resp_end, show=False, t_start=None if first else True, callbacks=callbacks)
        first = False
        action = task.read_action(b, tr)
        amp = task.reward(b, tr, action)
        r0, r1, b0, b1 = tr.rates
        verdict = "no action" if action == 0 else ("correct" if action == tr.correct else "wrong")
        line = (f"trial {tr.index + 1:2d}  stimulus {tr.stimulus} (wants {tr.correct})  action {action}  {verdict:<9}  "
                f"motor halves {b0:.1f}/{b1:.1f} -> {r0:.1f}/{r1:.1f} Hz  outcome {amp:+.2f} nA  "
                f"dopamine {da.level:.2f}  [{(time.time() - t_wall) / 60:.0f} min]")
        lines.append(line)
        say(line)
    b.run(task.tstop, show=False, t_start=True, callbacks=callbacks)
    sc = task.score()
    bar.close(f"{len(task.trials)} trials, {sc['correct']} correct, {task.tstop / 1000:.1f} s simulated")
    return task, b, lines


def main():
    ap = argparse.ArgumentParser()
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
    task, b, lines = run(a)
    sc = task.score()
    half = len(task.trials) // 2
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
        res = Result(ok, f"first half {sc1['pct']:.0f}% correct, second half {sc2['pct']:.0f}% ({sc2['correct']}/{sc2['n']}); "
                         f"stimulus decodable from sensory L2/3 in {dec:.0f}%", [])
        results.append((Test("learns the mapping from reward", lambda m: res, "second half >= 75% correct and better than the first"), res))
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
