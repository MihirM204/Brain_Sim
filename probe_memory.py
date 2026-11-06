"""
Fast search for settings that give working memory (stage 5 tuning tool).

Learning is slow, so this skips it: assemblies for patterns A, B and C are
wired in directly. For every cell in those blobs, its recurrent inputs are
rescaled so that a fraction `share` comes from its own blob and the rest
from everywhere else, keeping its total input fixed (what learning plus
normalization can at best achieve). Setting the share per cell gives every
assembly the same self-excitation whatever its size; scaling by a fixed
gain did not, and the largest blob kept switching itself on.
Blob D is left unwired as the control. Then each setting gets one short
test (3.4 s of simulated time):

    settle (with a reset to clear the start-up burst) -> cue A -> 1 s delay
    -> reset -> cue D -> 1 s delay -> reset

and is scored on four things:
  persistence  A's assembly still fires during the late delay, others don't
  quiet start  no assembly is active before any cue (no spontaneous ignition)
  reset        the reset signal switches the memory off
  control      cueing unwired D leaves nothing behind

Every setting runs in its own process on one core, so a 12-core Mac tests
12 settings at a time.

Examples
  python probe_memory.py                          # default grid, all cores
  python probe_memory.py --cells 3000 --jobs 10
  python probe_memory.py --grid nmda_ratio=2,2.4 share=0.7,0.8 ie_gain=2.5,3
  python probe_memory.py --one nmda_ratio=2.4 share=0.8   # inspect one setting

The best passing setting is saved to memory_params.json, which
stage5_memory.py picks up automatically.
"""
import argparse
import csv
import itertools
import json
import os
import subprocess
import sys
import time

import progress  # noqa: F401  (silences NEURON's DISPLAY warning in workers)

# Round 7. Best so far (Mac sweep, 4 Nov): NMDA 2.0, share 0.7, background
# 0.55, bumpiness 0.35 -> quiet start, A holds 32 Hz, others silent, reset
# works. Still failing: activity spreads to cells outside assemblies (~8 Hz)
# and cueing D switches on a neighbouring assembly. Next: wider gaps between
# patches (smaller patches) and stronger inhibition. 18 settings.
DEFAULT_GRID = {
    "share": [0.65, 0.7, 0.75],
    "ie_gain": [2.5, 2.75, 3.0],
    "map_sigma": [0.25, 0.3],
}
DEFAULT_SET = {"nmda_ratio": 2.0, "bg_scale": 0.55, "bg_noise": 0.35}
DEFAULT_CELLS = 1200
T = dict(cueA=600.0, cueD=2000.0, tstop=3400.0, pre=(350.0, 600.0))


# ------------------------------------------------------------- one setting
def imprint(net, share):
    """Wire assemblies A-C in: each blob cell gets the fraction `share` of its
    recurrent input from its own blob, total input unchanged."""
    import numpy as np
    blob = net["blob"]
    for post, ncs in net["ee_by_post"].items():
        k = blob[post]
        if k < 0 or k == 3:
            continue
        pres = [pr for po, pr, _ in net["ee_ncs_by_post"][post]]
        same = np.array([blob[p] == k for p in pres])
        if not same.any() or same.all():
            continue
        w = np.array([nc.weight[0] for nc in ncs])
        total, w_same, w_rest = w.sum(), w[same].sum(), w[~same].sum()
        f_same = share * total / w_same
        f_rest = (1 - share) * total / w_rest
        for nc, s_, wi in zip(ncs, same, w):
            nc.weight[0] = wi * (f_same if s_ else f_rest)


def run_one(params, n_cells, seed):
    import numpy as np
    from neuron import h
    import stage5_memory as s5
    share = params.get("share", 0.75)
    s5.C5.update({k: v for k, v in params.items() if k in s5.C5})
    net = s5.build(n_cells, seed, 1, show=False)
    by = {}
    for po, pr, nc in net["ee_ncs"]:
        by.setdefault(po, []).append((po, pr, nc))
    net["ee_ncs_by_post"] = by
    imprint(net, share)

    proto = [("pre", "A", T["cueA"], "memory"), ("pre", "D", T["cueD"], "memory")]
    s5.set_learning(net, False)                  # test only: nothing learns
    h.dt = 0.025
    h.finitialize(-65)
    s5.schedule(net, proto, T["tstop"], net["rng"])
    h.continuerun(T["tstop"])

    t = net["spk_t"].as_numpy()
    i = net["spk_id"].as_numpy().astype(int)
    blob, ne = net["blob"], net["n_exc"]
    groups = {"A": np.where(blob == 0)[0], "BC": np.where((blob == 1) | (blob == 2))[0],
              "B": np.where(blob == 1)[0], "C": np.where(blob == 2)[0],
              "D": np.where(blob == 3)[0], "ns": np.where(blob < 0)[0],
              "asm": np.where(blob >= 0)[0]}
    member = np.full(ne, "", object)
    for g_, idx in groups.items():
        if g_ != "asm":
            member[idx] = g_

    def rate(group, a, b):
        cells = groups[group]
        m = (t >= a) & (t < b) & (i < ne)
        return float(np.isin(i[m], cells).sum() / max(len(cells), 1) / ((b - a) / 1000))

    cA, cD = T["cueA"], T["cueD"]
    C = s5.C5
    late = lambda c: (c + C["cue_ms"] + 600, c + C["cue_ms"] + 1000)
    after = lambda c: c + C["cue_ms"] + C["delay_ms"] + C["reset_ms"] + 50
    m = dict(
        base=rate("asm", *T["pre"]),
        A_pre=rate("A", *T["pre"]), BC_pre=rate("BC", *T["pre"]), D_pre=rate("D", *T["pre"]),
        BC_startup=rate("BC", 20, 100),           # before the settle reset
        B_pre=rate("B", *T["pre"]), C_pre=rate("C", *T["pre"]),
        A_cue=rate("A", cA, cA + 100),
        A_late=rate("A", *late(cA)),
        others_late=rate("BC", *late(cA)),
        D_late_A=rate("D", *late(cA)),
        ns_late=rate("ns", *late(cA)),
        A_after_reset=rate("A", after(cA), cD),
        D_cue=rate("D", cD, cD + 100),
        D_late=rate("D", *late(cD)),
        ABC_late_D=float(np.mean([rate("A", *late(cD)), rate("BC", *late(cD))])),
        A_late_D=rate("A", *late(cD)), B_late_D=rate("B", *late(cD)), C_late_D=rate("C", *late(cD)),
        end=rate("asm", after(cD), T["tstop"]),
        blob_cells=int(len(groups["A"])),
    )
    m["ABC_max_D"] = max(m["A_late_D"], m["B_late_D"], m["C_late_D"])
    m.update(evaluate(m))
    return m


def evaluate(m):
    """Pass/fail checks and a single score (higher is better)."""
    persist = m["A_late"] - max(m["others_late"], m["D_late_A"])
    checks = {
        "persists": persist > 5 and m["A_late"] > 1.8 * max(m["base"], 1),
        "quiet_start": max(m["A_pre"], m["B_pre"], m["C_pre"], m["D_pre"]) < 10,
        "resets": m["A_after_reset"] < m["base"] + 4,
        # cueing untrained D must leave nothing on: neither D nor any assembly
        "control": max(m["D_late"], m["ABC_max_D"]) < m["base"] + 5,
        "no_spread": m["ns_late"] < m["base"] + 5,
    }
    penalty = (2 * max(0, m["base"] - 12) + max(0, m["A_after_reset"] - m["base"] - 4)
               + max(0, max(m["D_late"], m["ABC_max_D"]) - m["base"] - 5)
               + max(0, m["ns_late"] - m["base"] - 5))
    return dict(persist=persist, score=persist - penalty, passed=all(checks.values()),
                failed=",".join(k for k, v in checks.items() if not v))


# ------------------------------------------------------------------ driver
def parse_kv(items):
    out = {}
    for it in items:
        k, v = it.split("=")
        vals = [float(x) for x in v.split(",")]
        out[k] = vals
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", type=int, default=DEFAULT_CELLS)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2)))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--grid", nargs="*", help="name=v1,v2 ... (replaces the default grid)")
    ap.add_argument("--set", nargs="*", default=[], help="name=value fixed for every run")
    ap.add_argument("--one", nargs="*", help="run a single setting and print its numbers")
    ap.add_argument("--out", default="probe_results.csv")
    ap.add_argument("--worker", help=argparse.SUPPRESS)
    a = ap.parse_args()

    if a.worker:                                  # child process: one setting
        job = json.loads(a.worker)
        res = run_one(job["params"], job["cells"], job["seed"])
        print("RESULT " + json.dumps(res), flush=True)
        return

    fixed = {**({} if a.grid else DEFAULT_SET), **{k: v[0] for k, v in parse_kv(a.set).items()}}
    if a.one is not None:
        params = {**fixed, **{k: v[0] for k, v in parse_kv(a.one).items()}}
        print(f"{a.cells} cells, settings {params}")
        res = run_one(params, a.cells, a.seed)
        for k, v in res.items():
            print(f"  {k:<14} {v:.2f}" if isinstance(v, float) else f"  {k:<14} {v}")
        return

    grid = parse_kv(a.grid) if a.grid else DEFAULT_GRID
    names = list(grid)
    combos = [dict(zip(names, vals), **fixed) for vals in itertools.product(*grid.values())]
    print(f"Testing {len(combos)} settings on {a.cells:,}-cell networks, {a.jobs} at a time "
          f"({T['tstop'] / 1000:.1f} s simulated each)\n")

    here = os.path.dirname(os.path.abspath(__file__))
    pending = list(enumerate(combos))
    running, results = {}, [None] * len(combos)
    bar = progress.ProgressBar(len(combos), "settings")
    done = 0
    while pending or running:
        while pending and len(running) < a.jobs:
            idx, params = pending.pop(0)
            job = json.dumps(dict(params=params, cells=a.cells, seed=a.seed))
            env = dict(os.environ, OMP_NUM_THREADS="1")
            running[idx] = subprocess.Popen(
                [sys.executable, os.path.abspath(__file__), "--worker", job], cwd=here,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        for idx, proc in list(running.items()):
            if proc.poll() is None:
                continue
            out, err = proc.communicate()
            line = [l for l in out.splitlines() if l.startswith("RESULT ")]
            if line:
                results[idx] = {**combos[idx], **json.loads(line[0][7:])}
            else:
                results[idx] = {**combos[idx], "passed": False, "score": float("-inf"),
                                "failed": "crashed: " + err.strip().splitlines()[-1][:80]
                                if err.strip() else "crashed"}
            del running[idx]
            done += 1
        # redraw every half second so the line shows from the start and the
        # elapsed time keeps ticking while the first batch is still running
        n_pass = sum(1 for r in results if r and r.get("passed"))
        scores = [r["score"] for r in results if r]
        status = (f"{len(running)} running, {n_pass} passed, best score {max(scores):.1f}"
                  if scores else f"{len(running)} running, first results in a few minutes")
        bar.update(done, info=status)
        time.sleep(0.5)
    bar.close()

    rows = sorted(results, key=lambda r: (not r.get("passed", False), -r.get("score", -1e9)))
    cols = names + ["A_pre", "B_pre", "C_pre", "A_late", "others_late", "ns_late",
                    "A_after_reset", "D_late", "ABC_max_D", "score"]
    label = {"base": "start Hz", "A_pre": "A before", "B_pre": "B before", "C_pre": "C before", "A_late": "A delay", "others_late": "others", "ns_late": "outside",
             "ABC_max_D": "ABC in D", "map_sigma": "patch",
             "A_after_reset": "A reset", "D_late": "D delay", "nmda_ratio": "nmda",
             "ie_gain": "inhib", "ei_gain": "E->I", "nmda_sat": "nmda sat",
             "bg_scale": "backgrnd", "reset_w": "reset", "bg_noise": "bumpiness"}
    print("\n" + "".join(f"{label.get(c, c)[:10]:>11}" for c in cols) + "   result")
    for r in rows:
        vals = "".join(f"{r.get(c, float('nan')):11.2f}" for c in cols)
        print(vals + ("   PASS" if r.get("passed") else f"   fails: {r.get('failed', '')}"))
    with open(a.out, "w", newline="") as f:
        keys = sorted({k for r in rows for k in r})
        w = csv.DictWriter(f, keys)
        w.writeheader(); w.writerows(rows)
    print(f"\nAll numbers saved to {a.out}  (rates in Hz; A_late = cued assembly 0.6-1.0 s "
          f"into the delay, others_late = uncued assemblies)")

    passing = [r for r in rows if r.get("passed")]
    if passing:
        best = passing[0]
        keep = {k: best[k] for k in names + list(fixed) if k != "share"}
        keep["required_share"] = best.get("share")
        keep["probe_cells"] = a.cells
        # never overwrite settings already chosen for stage 5
        target = "memory_params.json"
        if os.path.exists(target):
            target = "memory_params_new.json"
        with open(target, "w") as f:
            json.dump(keep, f, indent=2)
        print(f"Best passing setting saved to {target}: {keep}")
        if target != "memory_params.json":
            print("(memory_params.json already exists and was left unchanged; stage 5 "
                  "keeps using it. Rename the new file to use it instead.)")
        print("Next: python stage5_memory.py --cells", a.cells, "--threads", a.jobs)
    else:
        top = rows[0]
        print("Nothing passed. Closest setting: " +
              ", ".join(f"{k}={top[k]}" for k in names) + f" (fails: {top.get('failed')})")
        print("Paste this table back to Claude to choose the next grid.")


if __name__ == "__main__":
    main()
