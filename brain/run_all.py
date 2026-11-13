"""
One regression command: cells (phase 1), regions (phase 2) and loops
(phase 3), one PASS/FAIL table with the date and scale.

    python brain/run_all.py                 # cells + regions + loops
    python brain/run_all.py --quick         # cells + regions only (minutes)
    python brain/run_all.py --scale 1.0     # override config.json's scale
    python brain/run_all.py --only regions  # one phase (cells / regions / loops)
    python brain/run_all.py --only msn basal_ganglia basal_ganglia-thalamus   # named tests

Each test runs in its own process (clean NEURON state; one crash cannot
take the rest down). Scale reaches the children through BRAIN_SCALE.
Child output goes to brain/results/run_all/<name>.log; the table is
printed and written to brain/results/run_all_s<scale>.txt. Run this after
every model change. Exit code 1 if anything failed.
"""
import argparse
import datetime
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import progress  # noqa: E402


PHASES = {"cells": "1 cell", "regions": "2 region", "loops": "3 loop"}


def items(select):
    """Every test, or those whose phase (cells / regions / loops) or name is in select."""
    os.chdir(HERE)
    from brain.cells import REGISTRY as CELLS
    from brain.loops import LOOPS
    from brain.regions import REGISTRY as REGIONS
    out = ([("1 cell", n, ["run_cell.py", n]) for n in CELLS] +
           [("2 region", n, ["run_region.py", n]) for n in REGIONS] +
           [("3 loop", n, ["run_loop.py", n]) for n in LOOPS])
    bad = [x for x in select if x not in PHASES and x not in {n for _, n, _ in out}]
    if bad:
        raise SystemExit(f"unknown phase or test name(s): {', '.join(bad)}")
    want_ph = {PHASES[x] for x in select if x in PHASES}
    return [x for x in out if x[0] in want_ph or x[1] in select]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="cells + regions only")
    ap.add_argument("--only", nargs="+", metavar="NAME",
                    help="phases (cells, regions, loops) and/or test names (e.g. msn basal_ganglia basal_ganglia-thalamus)")
    ap.add_argument("--scale", type=float, default=None, help="override config.json scale (sets BRAIN_SCALE)")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--figures", action="store_true", help="also redraw the figures (off: faster, keeps stored figures)")
    a = ap.parse_args()

    if a.scale is not None:
        os.environ["BRAIN_SCALE"] = str(a.scale)
    from brain.regions.base import CONFIG     # after BRAIN_SCALE is set
    scale = CONFIG.get("scale", 1.0)
    select = a.only or (["cells", "regions"] if a.quick else list(PHASES))
    todo = items(select)
    phases = select
    logdir = os.path.join(HERE, "results", "run_all")
    os.makedirs(logdir, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"run_all  {stamp}  scale {scale:g}  phases: {', '.join(phases)}  ({len(todo)} tests)", flush=True)

    tty = sys.stdout.isatty()

    def say(line):
        if tty:
            sys.stdout.write("\r\033[K")
        print(line, flush=True)

    bar = progress.ProgressBar(len(todo), label="run_all")
    rows, t_all = [], time.time()
    for i, (phase, name, cmd) in enumerate(todo):
        bar.update(i, phase=name)
        args = [sys.executable, os.path.join(HERE, cmd[0])] + cmd[1:]
        if not a.figures:
            args.append("--no-figure")
        if a.threads and cmd[0] != "run_cell.py":
            args += ["--threads", str(a.threads)]
        t0 = time.time()
        log = os.path.join(logdir, f"{phase.split()[1]}_{name}.log")
        with open(log, "w") as f:
            r = subprocess.run(args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
        dt = time.time() - t0
        text = open(log).read()
        if r.returncode == 0:
            status = "PASS"
        elif "[OUT]" in text:
            status = "FAIL"
        else:
            status = "ERROR"        # crashed before reporting
        fails = [ln.strip()[6:].split("  ")[0].strip() for ln in text.splitlines() if ln.strip().startswith("[OUT]")]
        rows.append((phase, name, status, dt, fails))
        say(f"  {phase:<9} {name:<30} {status:<5} {dt:6.0f} s" + (f"   out: {'; '.join(fails)}" if fails else ""))
    bar.close()

    n_pass = sum(r[2] == "PASS" for r in rows)
    lines = [f"run_all  {stamp}  scale {scale:g}  phases: {', '.join(phases)}",
             f"{'phase':<9} {'test':<30} {'result':<6} {'time':>7}  failing checks"]
    for phase, name, status, dt, fails in rows:
        lines.append(f"{phase:<9} {name:<30} {status:<6} {dt:6.0f}s  {'; '.join(fails)}")
    lines.append(f"total: {n_pass}/{len(rows)} PASS in {(time.time() - t_all) / 60:.1f} min   (logs: brain/results/run_all/)")
    print("\n" + "\n".join(lines), flush=True)
    tag = "_quick" if a.quick else ("_only" if a.only else "")
    out = os.path.join(HERE, "results", f"run_all_s{scale:g}{tag}.txt")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"table: {os.path.relpath(out, ROOT)}")
    sys.exit(0 if n_pass == len(rows) else 1)


if __name__ == "__main__":
    main()
