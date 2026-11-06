"""
Test one cell type (or all of them) against its signature.

    python brain/run_cell.py modulator
    python brain/run_cell.py --all
    python brain/run_cell.py relay --no-figure

Each cell's figure is saved to brain/results/<name>.png and a pass/fail
line per test is printed. Exit code is 1 if any test failed.
"""
import argparse
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))          # so `import brain` and `import progress` work
os.chdir(HERE)                                      # NEURON loads ./x86_64 or ./arm64 from the cwd

import progress  # noqa: E402,F401  (silences NEURON's DISPLAY warning)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from neuron import h  # noqa: E402

from brain.cells import REGISTRY  # noqa: E402

for mech in ("na", "kdr", "hh2", "it", "it2", "ih", "kca", "cad", "nap", "ka", "kir", "km", "cal"):
    if not hasattr(h, mech):
        raise SystemExit(f"Mechanism '{mech}' not found: run `nrnivmodl mod` inside the brain folder first.")


def run_one(name, figure=True, verbose=True):
    mod = importlib.import_module(REGISTRY[name])
    results = []
    for test in mod.TESTS:
        cell = mod.Cell()
        res = test.run(cell)
        results.append((test, res))
        if verbose:
            print(f"  [{'OK ' if res.passed else 'OUT'}] {test.name:<34} {res.detail}")
            print(f"        expected: {test.expect}")
    if verbose:
        print(f"  {mod.Cell().describe()}")
    if figure:
        os.makedirs("results", exist_ok=True)
        n = len(results)
        fig, axes = plt.subplots(n, 1, figsize=(11, 2.6 * n), squeeze=False)
        for ax, (test, res) in zip(axes[:, 0], results):
            for label, t, v in res.traces:
                ax.plot(t, v, lw=0.8, label=label)
            ax.set_title(f"{test.name}: {'PASS' if res.passed else 'FAIL'}   ({res.detail})", fontsize=9,
                         color="black" if res.passed else "#c0392b")
            ax.set_ylabel("mV")
            if len(res.traces) > 1:
                ax.legend(fontsize=7, loc="upper right")
        axes[-1, 0].set_xlabel("time (ms)")
        fig.suptitle(f"{name}: {mod.Cell.__doc__.strip().splitlines()[0] if mod.Cell.__doc__ else ''}", fontsize=10)
        fig.tight_layout()
        path = os.path.join("results", f"{name}.png")
        fig.savefig(path, dpi=110)
        plt.close(fig)
        if verbose:
            print(f"  figure: brain/results/{name}.png")
    return all(r.passed for _, r in results)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cell", nargs="?", help="cell name, one of: " + ", ".join(REGISTRY))
    ap.add_argument("--all", action="store_true", help="test every cell that has been written")
    ap.add_argument("--no-figure", action="store_true")
    a = ap.parse_args()

    names = list(REGISTRY) if a.all else ([a.cell] if a.cell else [])
    if not names:
        ap.error("give a cell name or --all")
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
        ok = run_one(name, figure=not a.no_figure)
        summary.append((name, "PASS" if ok else "FAIL"))
        any_fail |= not ok
    if a.all:
        print("\nSummary")
        for name, status in summary:
            print(f"  {name:<16} {status}")
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
