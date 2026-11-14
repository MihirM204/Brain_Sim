"""
Learned cortex -> striatum weights by source and channel, from the weight
files the bench saves (--save-weights / --learning).

    python brain/weights_by_channel.py brain/results/bench/learn_3_covariance_s9_s1_weights.npz --seed 1

Files saved before 14 Nov 2026 have no channel labels: the script then
rebuilds the basal ganglia and its input wiring for that seed (no
simulation; same seed = same synapses) to recover them, so run it with the
model the file was learned under.
Prints mean w/w0 onto the D1 and D2 cells of channels 0 (action 1), 1
(non-motor) and 2 (action 2), per source: motor L5 halves, prefrontal,
association, and the sensory L5 columns A / B / go.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(HERE)

import numpy as np  # noqa: E402


def labels_for(seed):
    """Rebuild the bench wiring for this seed and return {label: (pre, post)}."""
    import argparse as ap_
    from brain import bench_striatum as B
    from brain.regions.base import CONFIG
    a = ap_.Namespace(threads=1, seed=seed, lateral=None, ctx_w=None, go_w=None, nmda=None, stim_hz=None,
                      iti=None, wrong_r=None, elig=None, a_cov=None)
    scale = CONFIG.get("scale", 1.0)
    nn = lambda module, pop: int(round(CONFIG[module][pop] * scale))
    bg = B.build_bg(a, 100.0)
    pops = B.make_pops(nn)
    for g in pops.values():
        g.set_trains([np.zeros(0) for _ in range(g.n)])
    B.wire_bg(bg, pops)
    return {lab: B.synapse_index(bg, lab) for lab in bg.ncs if lab.endswith("basal_ganglia:cortex")}, pops


def table(path, seed):
    d = np.load(path)
    labels = [k for k in d.files if "|" not in k]
    if all(k + "|post" in d.files for k in labels):
        idx = {k: (d[k + "|pre"], d[k + "|post"]) for k in labels}
        from brain.regions.base import CONFIG
        n = {"motor_cortex": CONFIG["motor_cortex"]["l5"], "sensory_cortex": CONFIG["sensory_cortex"]["l5"]}
        n = {k: int(round(v * CONFIG.get("scale", 1.0))) for k, v in n.items()}
    else:
        idx, pops = labels_for(seed)
        n = {"motor_cortex": pops[("motor_cortex", "l5")].n, "sensory_cortex": pops[("sensory_cortex", "l5")].n}
    rows = []
    for lab in labels:
        src = lab.split(".")[1]
        w, (pre, post) = d[lab], idx[lab]
        assert len(w) == len(pre), f"{lab}: {len(w)} weights, {len(pre)} synapses (different build?)"
        if src == "motor_cortex":
            groups = [("motor h0 (action 1's half)", pre < n[src] // 2 + n[src] % 2),
                      ("motor h1 (action 2's half)", pre >= n[src] // 2 + n[src] % 2)]
        elif src == "sensory_cortex":
            cols = np.array_split(np.arange(n[src]), 3)
            groups = [(f"sensory col {c}", np.isin(pre, cols[i])) for i, c in enumerate("ABG")]
        else:
            groups = [(src.replace("_cortex", ""), np.ones(len(pre), bool))]
        for name, m in groups:
            cells = []
            for ch in (0, 1, 2):
                for kind, code in (("D1", 1), ("D2", 2)):
                    mm = m & (post == ch * 10 + code)
                    cells.append(f"{w[mm].mean():5.2f}" if mm.any() else "    -")
            rows.append(f"  {name:<28} " + "   ".join(f"{cells[2 * c]} {cells[2 * c + 1]}" for c in range(3)))
    head = f"  {'source':<28} " + "   ".join(f"ch{c} D1 / D2" for c in range(3))
    return [os.path.basename(path), head] + rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--seed", type=int, default=None, help="seed of the run (default: from the file name ..._s<seed>_weights.npz)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    lines = []
    for f in a.files:
        f = f if os.path.isabs(f) else os.path.join(ROOT, f)
        seed = a.seed or int(os.path.basename(f).split("_weights")[0].rsplit("_s", 1)[1])
        lines += table(f, seed) + [""]
    print("\n".join(lines))
    if a.out:
        with open(a.out if os.path.isabs(a.out) else os.path.join(ROOT, a.out), "w") as fh:
            fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
