"""
Shared reporting for the runners: print the test lines, write
results/<prefix>_<name>.txt and draw results/<prefix>_<name>.png from the
traces each Result carries ("raster:", "rate:", "level:" or a voltage).
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def report(name, results, prefix="region", figure=True, verbose=True, extra_lines=()):
    lines = []
    for test, res in results:
        lines.append(f"  [{'OK ' if res.passed else 'OUT'}] {test.name:<40} {res.detail}")
        lines.append(f"        expected: {test.expect}")
    lines.extend(extra_lines)
    passed = all(r.passed for _, r in results)
    lines.append(f"  {name}: {'PASS' if passed else 'FAIL'}")
    if verbose:
        print(lines[-1], flush=True)
    out = os.path.join(HERE, "results")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, f"{prefix}_{name}.txt"), "w") as f:
        f.write(f"{name}\n" + "\n".join(lines) + "\n")
    if figure:
        panels = [(t, r, tr) for t, r in results for tr in r.traces]
        n = max(len(panels), 1)
        fig, axes = plt.subplots(n, 1, figsize=(12, 2.4 * n), squeeze=False)
        for ax, (test, res, (label, x, y)) in zip(axes[:, 0], panels):
            if label.startswith("raster:"):
                ax.scatter(x, y, s=2, c="k", marker="|")
                ax.set_ylabel("cell")
            elif label.startswith("rate:"):
                ax.plot(x, y, lw=1.0)
                ax.set_ylabel("Hz")
            elif label.startswith("level:"):
                ax.plot(x, y, lw=1.2, color="#8e44ad")
                ax.set_ylabel("level")
            else:
                ax.plot(x, y, lw=0.7)
                ax.set_ylabel("mV")
            ax.set_title(f"{test.name} - {label.split(':', 1)[-1]}   [{'PASS' if res.passed else 'FAIL'}]",
                         fontsize=9, color="black" if res.passed else "#c0392b")
        axes[-1, 0].set_xlabel("time (ms)")
        fig.suptitle(f"{name}: {'PASS' if passed else 'FAIL'}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, 0.98))
        fig.savefig(os.path.join(out, f"{prefix}_{name}.png"), dpi=100)
        plt.close(fig)
        if verbose:
            print(f"  figure: brain/results/{prefix}_{name}.png")
    return passed
