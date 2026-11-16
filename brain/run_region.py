"""
Run one brain region's signature tests.

    python brain/run_region.py brainstem
    python brain/run_region.py brainstem --threads 10 --no-figure
    python brain/run_region.py --all

Each region module defines build(**opts) -> Region and TESTS, a list of
Test objects whose run(build) returns a Result. The runner prints the
results, writes brain/results/region_<name>.png (rasters and traces) and
brain/results/region_<name>.txt (the same text as printed).
"""
import argparse
import gc
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))

import progress  # noqa: E402,F401
from neuron import h  # noqa: E402

from brain.regions import REGISTRY  # noqa: E402
from brain.report import report  # noqa: E402

if not hasattr(h, "hh2"):
    raise SystemExit("Mechanisms not compiled: run `nrnivmodl mod` inside the brain folder first.")


def run_one(name, threads, figure=True, verbose=True):
    mod = importlib.import_module(REGISTRY[name])
    raw = (lambda **kw: mod.build(name=name, threads=threads, **kw)) if "cortex" in name else (lambda **kw: mod.build(threads=threads, **kw))

    def build(**kw):
        # free the previous builds' NEURON objects now, between runs, rather than whenever Python's cycle
        # collector happens to run: the basal_ganglia test segfaulted in NEURON's threaded event delivery
        # (16 Nov 2026, twice) and hung (15 Nov) only as its 4th test, after three earlier builds; alone it passed
        gc.collect()
        return raw(**kw)
    lines, results = [], []
    tests = list(mod.TESTS) + ([mod.area_test(name)] if hasattr(mod, "area_test") else [])
    for test in tests:
        res = test.run(build)
        results.append((test, res))
        lines.append(f"  [{'OK ' if res.passed else 'OUT'}] {test.name:<40} {res.detail}")
        lines.append(f"        expected: {test.expect}")
        if verbose:
            print("\n".join(lines[-2:]), flush=True)
    return report(name, results, prefix="region", figure=figure, verbose=verbose)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("region", nargs="?", help="one of: " + ", ".join(REGISTRY))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--no-figure", action="store_true")
    a = ap.parse_args()
    names = list(REGISTRY) if a.all else ([a.region] if a.region else [])
    if not names:
        ap.error("give a region name or --all")
    summary, any_fail = [], False
    for name in names:
        try:
            importlib.import_module(REGISTRY[name])
        except ModuleNotFoundError:
            if a.all:
                summary.append((name, "not written yet"))
                continue
            raise
        print(f"\n{name}")
        ok = run_one(name, a.threads, figure=not a.no_figure)
        summary.append((name, "PASS" if ok else "FAIL"))
        any_fail |= not ok
    if a.all:
        print("\nSummary")
        for name, status in summary:
            print(f"  {name:<20} {status}")
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
