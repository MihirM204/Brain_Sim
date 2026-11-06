"""
Run the loop tests (phase 3): modules joined by the connectome.

    python brain/run_loop.py basal_ganglia-thalamus
    python brain/run_loop.py --all [--threads N] [--no-figure]

Writes brain/results/loop_<name>.png and .txt.
"""
import argparse
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))

import progress  # noqa: E402,F401
from neuron import h  # noqa: E402

if not hasattr(h, "hh2"):
    raise SystemExit("Mechanisms not compiled: run `nrnivmodl mod` inside the brain folder first.")

from brain.assembly import Brain  # noqa: E402
from brain.loops import LOOPS  # noqa: E402
from brain.regions import REGISTRY  # noqa: E402
from brain.report import report  # noqa: E402
from brain.testing import Test, Result  # noqa: E402


def run_one(name, threads, figure=True, verbose=True):
    region, tests = LOOPS[name]
    last = {}

    def make(**kw):
        b = Brain(threads=threads, **kw)
        last["brain"] = b
        return b

    if region is not None:        # the loop lives inside one module: its own tests cover it
        mod = importlib.import_module(REGISTRY[region])
        make = lambda **kw: mod.build(threads=threads, **kw)
    results, extra = [], []
    for test in tests:
        res = test.run(make)
        results.append((test, res))
        if verbose:
            print(f"  [{'OK ' if res.passed else 'OUT'}] {test.name:<40} {res.detail}\n        expected: {test.expect}", flush=True)
        if "brain" in last:
            b = last["brain"]
            t0, t1 = getattr(b, "health_window", (500, b.tstop))   # tests set this to exclude their stimulus
            ok, lines = b.health_lines(t0, t1)
            hres = Result(ok, "every population inside its physiological range" if ok else
                          "out of range: " + ", ".join(ln.split()[1] for ln in lines if ln.strip().startswith("OUT")), [])
            results.append((Test("health of every region (last assembly)", lambda m: hres, "rates in range, no runaway"), hres))
            extra += [f"        health of the last assembly ({b.n_cells()} cells, {b.n_compartments()} compartments, {b.wall:.0f} s; {t0:.0f}-{t1:.0f} ms):"] + lines
            if verbose:
                print("\n".join(extra[-len(lines) - 1:]), flush=True)
    return report(name, results, prefix="loop", figure=figure, verbose=verbose, extra_lines=extra)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("loop", nargs="?", help="one of: " + ", ".join(LOOPS))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--no-figure", action="store_true")
    a = ap.parse_args()
    names = list(LOOPS) if a.all else ([a.loop] if a.loop else [])
    if not names:
        ap.error("give a loop name or --all")
    summary, any_fail = [], False
    for name in names:
        print(f"\n{name}")
        ok = run_one(name, a.threads, figure=not a.no_figure)
        summary.append((name, "PASS" if ok else "FAIL"))
        any_fail |= not ok
    if a.all:
        print("\nSummary")
        for name, status in summary:
            print(f"  {name:<30} {status}")
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
