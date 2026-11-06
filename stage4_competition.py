"""
Stage 4: competition -> different cells learn different patterns.

Builds on stages 2-3 (same column, same STDP input synapses) and adds the
two mechanisms real cortex uses to make learning selective:

1. Synaptic normalization: every excitatory cell has a fixed budget of total
   input weight. After each training trial its plastic weights are rescaled
   to that budget, so when one input group grows the others must shrink.
2. Lateral inhibition: inhibitory -> excitatory synapses are scaled up
   (--inhibition), so strongly driven cells suppress their neighbours.

Task
- 200 input fibres in 4 groups of 50 (patterns A, B, C, D).
- Train on A, B and C interleaved. D is never trained: it is the control.
- Pre-test and post-test (learning frozen) present all four patterns.

Measures
- Selectivity: how strongly each cell prefers its best pattern over the rest.
- Ownership: how many strongly selective cells each pattern has.
- Decoding: from 25 randomly chosen cells, can a simple readout tell which
  pattern was shown? (Many random subsets, cross-validated.) Small subsets
  are used on purpose: with thousands of cells everything is decodable, so
  the test is whether learning packs the information into fewer cells.

Run (once):  nrnivmodl mod
Then:        python benchmark.py                      # pick a size
             python stage4_competition.py --cells 10000 --threads 12
"""
import argparse
import os
import sys
import time

import progress  # must come before neuron: silences the DISPLAY warning
progress.use_backend("--live" in sys.argv)
import matplotlib
matplotlib.use(os.environ["BRAINSIM_BACKEND"])
import matplotlib.pyplot as plt
import numpy as np
from neuron import h

import stage2_network as s2
import stage3_learning as s3

PATTERNS = ["A", "B", "C", "D"]
TRAINED = ["A", "B", "C"]
COLORS = {"A": "#c0392b", "B": "#2471a3", "C": "#27ae60", "D": "#8e44ad"}

# Normalization caps each cell's total input, so learning can run 4x faster
# than in stage 3 without the network running away.
s3.IN.update(Aplus=0.20, Aminus=0.21)

C4 = dict(
    reps_test=8, reps_train=15,          # per pattern
    normalize=True,
    inhibition=1.5,                       # multiplier on I->E weights
    decode_cells=25, decode_draws=200,
    selective_ratio=2.0,                  # "strongly selective": best >= 2x mean of others
)


def make_protocol(rng):
    trial = s3.IN["stim_ms"] + s3.IN["gap_ms"]
    proto, t = [], 200.0
    for phase, stims in (("pre", PATTERNS * C4["reps_test"]),
                         ("train", TRAINED * C4["reps_train"]),
                         ("post", PATTERNS * C4["reps_test"])):
        for s in rng.permutation(stims):
            proto.append((phase, str(s), t))
            t += trial
    return proto, t


def input_spike_times(proto, tstop, rng):
    n = s3.IN["n_inputs"]
    g = n // len(PATTERNS)
    edges, rates = [0.0], [np.full(n, s3.IN["rate_off"])]
    for _, stim, t0 in proto:
        r = np.full(n, s3.IN["rate_off"])
        k = PATTERNS.index(stim)
        r[k * g:(k + 1) * g] = s3.IN["rate_on"]
        edges += [t0, t0 + s3.IN["stim_ms"]]
        rates += [r, np.full(n, s3.IN["rate_off"])]
    edges.append(tstop)
    times = [[] for _ in range(n)]
    for (a, b), r in zip(zip(edges[:-1], edges[1:]), rates):
        counts = rng.poisson(r * (b - a) / 1000.0)
        for i in range(n):
            times[i].extend(np.sort(rng.uniform(a, b, counts[i])))
    return times


def build_all(n_cells, seed, threads, show=True):
    """Column + plastic input layer, with lateral inhibition applied."""
    saved = dict(s2.P["w"])
    s2.P["w"]["IE"] = saved["IE"] * C4["inhibition"]
    try:
        net = s2.build(n_cells, seed, threads, show)
    finally:
        s2.P["w"].update(saved)
    s3.add_inputs(net)
    # group each excitatory cell's plastic NetCons for normalization
    by_cell = {}
    for ci, k, nc in net["plastic"]:
        by_cell.setdefault(ci, []).append(nc)
    net["by_cell"] = by_cell
    # budget = starting total (weight[0]; weight[1] is only filled in at finitialize)
    net["budget"] = {ci: sum(nc.weight[0] for nc in ncs) for ci, ncs in by_cell.items()}
    return net


def group_weights(net):
    """Mean learned input weight for each pattern's fibre group."""
    g = s3.IN["n_inputs"] // len(PATTERNS)
    tot = np.zeros(len(PATTERNS)); cnt = np.zeros(len(PATTERNS))
    for _, k, nc in net["plastic"]:
        tot[k // g] += nc.weight[1]; cnt[k // g] += 1
    return {p: tot[i] / max(cnt[i], 1) for i, p in enumerate(PATTERNS)}


def normalize(net):
    wmax = s3.IN["w_max"]
    for ci, ncs in net["by_cell"].items():
        w = np.array([nc.weight[1] for nc in ncs])
        tot = w.sum()
        if tot <= 0:
            continue
        w = np.minimum(w * (net["budget"][ci] / tot), wmax)
        for nc, wi in zip(ncs, w):
            nc.weight[1] = wi


def trial_counts(net, proto, spk_t, spk_id, phase):
    """(n_trials x n_exc) spike counts and labels for one phase."""
    n_exc = net["n_exc"]
    X, y = [], []
    for ph, stim, t0 in proto:
        if ph != phase:
            continue
        m = (spk_t >= t0) & (spk_t < t0 + s3.IN["stim_ms"]) & (spk_id < n_exc)
        X.append(np.bincount(spk_id[m], minlength=n_exc))
        y.append(stim)
    return np.array(X, float), np.array(y)


def tuning(X, y):
    """Mean rate (Hz) of every cell for every pattern: (4 x n_exc)."""
    return np.array([X[y == p].mean(0) for p in PATTERNS]) / (s3.IN["stim_ms"] / 1000)


def selectivity(T):
    """Per cell: best pattern and (best - mean others)/(best + mean others)."""
    best = T.argmax(0)
    top = T.max(0)
    others = (T.sum(0) - top) / (len(PATTERNS) - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        si = np.where(top + others > 0, (top - others) / (top + others), 0)
        ratio = np.where(others > 0, top / others, np.where(top > 0, np.inf, 0))
    return best, si, ratio


def decode(X, y, rng, n_cells, draws):
    """Leave-one-out nearest-centroid accuracy on random cell subsets."""
    active = np.where(X.sum(0) > 0)[0]
    if len(active) < n_cells:
        return np.nan
    accs = []
    for _ in range(draws):
        cols = rng.choice(active, n_cells, replace=False)
        Z = X[:, cols]
        correct = 0
        for i in range(len(y)):
            m = np.ones(len(y), bool); m[i] = False
            cents = np.array([Z[m & (y == p)].mean(0) for p in PATTERNS])
            pred = PATTERNS[np.argmin(((cents - Z[i]) ** 2).sum(1))]
            correct += pred == y[i]
        accs.append(correct / len(y))
    return float(np.mean(accs))


def run(n_cells, threads, seed=1, out="stage4_competition.png", verbose=True, live=False):
    t0 = time.perf_counter()
    net = build_all(n_cells, seed, threads)
    rng = net["rng"]
    proto, tstop = make_protocol(rng)
    in_times = input_spike_times(proto, tstop, rng)
    if verbose:
        comp = sum(c.n_compartments() for c in net["cells"])
        print(f"{n_cells} cells, {comp:,} compartments, "
              f"{sum(net['n_syn'].values()):,} recurrent + {len(net['plastic']):,} "
              f"plastic synapses; {tstop / 1000:.1f} s simulated; "
              f"built in {time.perf_counter() - t0:.1f} s")

    h.dt = 0.025
    h.finitialize(-65)
    for trig, ts in zip(net["triggers"], in_times):
        for t in ts:
            trig.event(t)

    wall = time.perf_counter()
    trial = s3.IN["stim_ms"] + s3.IN["gap_ms"]
    n_exc, n_inh = net["n_exc"], n_cells - net["n_exc"]
    bar = progress.ProgressBar(tstop, "") if verbose else None
    dash = None
    if live:
        dash = progress.LiveDashboard(PATTERNS, COLORS,
                                      f"Stage 4 live: {n_cells:,} neurons")
        dash.add_weights(0.0, group_weights(net))
    names = {"pre": "pre-test", "train": "training", "post": "post-test"}
    for i, (ph, stim, t_on) in enumerate(proto):
        s3.set_learning(net, ph == "train")
        n_before = len(net["spk_t"])
        h.continuerun(t_on + trial)
        if ph == "train" and C4["normalize"]:
            normalize(net)
        new_t = net["spk_t"].as_numpy()[n_before:]
        new_id = net["spk_id"].as_numpy()[n_before:]
        rate_e = np.sum(new_id < n_exc) / n_exc / (trial / 1000)
        rate_i = np.sum(new_id >= n_exc) / max(n_inh, 1) / (trial / 1000)
        if bar:
            bar.update(h.t, phase=names[ph],
                       info=f"trial {i + 1}/{len(proto)}  E {rate_e:4.1f} Hz")
        if dash:
            dash.add_activity(h.t / 1000, rate_e, rate_i)
            on = (new_t >= t_on) & (new_t < t_on + s3.IN["stim_ms"]) & (new_id < n_exc)
            dash.add_response(ph, stim, np.sum(on) / n_exc / (s3.IN["stim_ms"] / 1000))
            if ph == "train":
                dash.add_weights(h.t / 1000, group_weights(net))
            dash.draw(names[ph])
    h.continuerun(tstop)
    if bar:
        bar.close()
    sim_min = (time.perf_counter() - wall) / 60

    spk_t = net["spk_t"].as_numpy().copy()
    spk_id = net["spk_id"].as_numpy().astype(int)
    Xpre, ypre = trial_counts(net, proto, spk_t, spk_id, "pre")
    Xpost, ypost = trial_counts(net, proto, spk_t, spk_id, "post")
    Tpre, Tpost = tuning(Xpre, ypre), tuning(Xpost, ypost)
    best_pre, si_pre, ratio_pre = selectivity(Tpre)
    best_post, si_post, ratio_post = selectivity(Tpost)
    responsive = (Tpre.max(0) > 0) | (Tpost.max(0) > 0)

    def owners(best, ratio):
        strong = responsive & (ratio >= C4["selective_ratio"])
        return {p: int(np.sum(strong & (best == i))) for i, p in enumerate(PATTERNS)}

    own_pre, own_post = owners(best_pre, ratio_pre), owners(best_post, ratio_post)
    drng = np.random.default_rng(seed + 99)
    acc_pre = decode(Xpre, ypre, drng, C4["decode_cells"], C4["decode_draws"])
    acc_post = decode(Xpost, ypost, drng, C4["decode_cells"], C4["decode_draws"])

    g = s3.IN["n_inputs"] // len(PATTERNS)
    w_by = {p: [] for p in PATTERNS}
    w0_by = {p: [] for p in PATTERNS}
    for _, k, nc in net["plastic"]:
        w_by[PATTERNS[k // g]].append(nc.weight[1])
        w0_by[PATTERNS[k // g]].append(nc.weight[0])

    gap_rate = lambda ph: np.mean([
        np.sum((spk_t >= t + s3.IN["stim_ms"]) & (spk_t < t + trial)
               & (spk_id < net["n_exc"])) for p, _, t in proto if p == ph
    ]) / net["n_exc"] / (s3.IN["gap_ms"] / 1000)

    res = dict(
        n_cells=n_cells, sim_minutes=sim_min, tstop=tstop,
        rate_pre=Tpre.mean(1), rate_post=Tpost.mean(1),
        si_pre=float(np.mean(si_pre[responsive])), si_post=float(np.mean(si_post[responsive])),
        own_pre=own_pre, own_post=own_post, acc_pre=acc_pre, acc_post=acc_post,
        w_mean={p: (np.mean(w0_by[p]), np.mean(w_by[p])) for p in PATTERNS},
        gap_pre=gap_rate("pre"), gap_post=gap_rate("post"),
    )

    if verbose:
        print(f"\nSimulation took {sim_min:.1f} min with {threads} threads\n")
        print(f"{'':26}{'A':>7}{'B':>7}{'C':>7}{'D (untrained)':>15}")
        print(f"{'mean rate before (Hz)':26}" + "".join(f"{v:7.1f}" for v in res["rate_pre"][:3])
              + f"{res['rate_pre'][3]:15.1f}")
        print(f"{'mean rate after  (Hz)':26}" + "".join(f"{v:7.1f}" for v in res["rate_post"][:3])
              + f"{res['rate_post'][3]:15.1f}")
        print(f"{'selective cells before':26}" + "".join(f"{own_pre[p]:7d}" for p in TRAINED)
              + f"{own_pre['D']:15d}")
        print(f"{'selective cells after':26}" + "".join(f"{own_post[p]:7d}" for p in TRAINED)
              + f"{own_post['D']:15d}")
        print(f"{'input weight (uS) start':26}" + "".join(f"{res['w_mean'][p][0]:7.4f}" for p in TRAINED)
              + f"{res['w_mean']['D'][0]:15.4f}")
        print(f"{'input weight (uS) end':26}" + "".join(f"{res['w_mean'][p][1]:7.4f}" for p in TRAINED)
              + f"{res['w_mean']['D'][1]:15.4f}")
        print(f"\nMean selectivity index (0 = no preference, 1 = responds to one pattern only): "
              f"{res['si_pre']:.3f} -> {res['si_post']:.3f}")
        print(f"Decoding accuracy from {C4['decode_cells']} random cells (chance 25%): "
              f"{acc_pre:.1%} -> {acc_post:.1%}")
        print(f"Stability: spontaneous E rate between stimuli {res['gap_pre']:.2f} -> "
              f"{res['gap_post']:.2f} Hz")

    if out:
        plot(net, res, Tpre, Tpost, best_post, ratio_post, responsive, w_by, w0_by,
             spk_t, spk_id, proto, tstop, out)
        if verbose:
            print(f"Saved {out}")
    return res


def plot(net, res, Tpre, Tpost, best_post, ratio_post, responsive, w_by, w0_by,
         spk_t, spk_id, proto, tstop, out):
    fig = plt.figure(figsize=(15, 10.5))
    gs = fig.add_gridspec(3, 4, height_ratios=[1.4, 1.1, 1.1], hspace=0.55, wspace=0.38)

    # raster of excitatory cells, sorted by learned preference
    ax = fig.add_subplot(gs[0, :])
    n_exc = net["n_exc"]
    strong = responsive & (ratio_post >= C4["selective_ratio"])
    order_key = np.where(strong, best_post, len(PATTERNS))
    order = np.lexsort((-Tpost.max(0), order_key))
    rank = np.empty(n_exc, int); rank[order] = np.arange(n_exc)
    m = spk_id < n_exc
    step = max(1, n_exc // 700)
    show = m & (rank[np.clip(spk_id, 0, n_exc - 1)] % step == 0)
    ax.scatter(spk_t[show] / 1000, rank[spk_id[show]], s=0.5, c="k", lw=0)
    for ph, stim, t in proto:
        ax.axvspan(t / 1000, (t + s3.IN["stim_ms"]) / 1000, color=COLORS[stim], alpha=0.16, lw=0)
    for ph, lab in (("pre", "pre-test"), ("train", "training on A, B, C"), ("post", "post-test")):
        ts = [t for p, _, t in proto if p == ph]
        ax.text(np.mean(ts) / 1000, n_exc * 1.02, lab, ha="center", fontsize=9)
    y0 = 0
    for i, p in enumerate(PATTERNS):
        n = int(np.sum(strong & (best_post == i)))
        if n >= 0.03 * n_exc:
            ax.text(tstop / 1000 * 1.003, y0 + n / 2, p, color=COLORS[p], va="center",
                    fontsize=9, fontweight="bold")
        y0 += n
    ax.set(xlim=(0, tstop / 1000), ylim=(0, n_exc * 1.08), xlabel="time (s)",
           ylabel="E cells (sorted by learned preference)",
           title=f"Excitatory spikes, {res['n_cells']:,} cells. Shading = pattern shown "
                 f"(red A, blue B, green C, purple D = never trained)")

    ax = fig.add_subplot(gs[1, 0])
    x = np.arange(4)
    for j, (lab, d) in enumerate((("before", res["own_pre"]), ("after", res["own_post"]))):
        ax.bar(x + (j - 0.5) * 0.38, [d[p] for p in PATTERNS], 0.36, label=lab,
               color=["#bbb", "#333"][j])
    top = max(max(res["own_pre"].values()), max(res["own_post"].values()), 1)
    ax.set(xticks=x, xticklabels=["A", "B", "C", "D\n(untrained)"], ylabel="cells",
           title="Strongly selective cells", ylim=(0, top * 1.35))
    ax.legend(fontsize=8, ncol=2, loc="upper center")

    ax = fig.add_subplot(gs[1, 1])
    for j, (lab, d) in enumerate((("before", res["rate_pre"]), ("after", res["rate_post"]))):
        ax.bar(x + (j - 0.5) * 0.38, d, 0.36, label=lab, color=["#bbb", "#333"][j])
    ax.set(xticks=x, xticklabels=["A", "B", "C", "D\n(untrained)"],
           ylabel="mean E rate (Hz)", title="Response to each pattern")

    ax = fig.add_subplot(gs[1, 2])
    bins = np.linspace(0, s3.IN["w_max"], 30)
    for p in PATTERNS:
        ax.hist(w_by[p], bins, histtype="step", lw=1.4, color=COLORS[p], label=p)
    ax.axvline(np.mean(w0_by["A"]), ls="--", c="k", lw=0.7)
    ax.set(xlabel="input weight after training (uS)", ylabel="synapses",
           title="Learned weights (dashed = start)")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[1, 3])
    ax.bar([0, 1], [res["acc_pre"], res["acc_post"]], color=["#bbb", "#333"], width=0.6)
    ax.axhline(0.25, ls="--", c="k", lw=0.7)
    ax.text(1.35, 0.26, "chance", fontsize=8)
    ax.set(xticks=[0, 1], xticklabels=["before", "after"], ylim=(0, 1),
           ylabel="accuracy", title=f"Decoding from {C4['decode_cells']} random cells")

    # tuning curves of the most selective cells for each trained pattern
    for j, (T, lab) in enumerate(((Tpre, "before"), (Tpost, "after"))):
        ax = fig.add_subplot(gs[2, j * 2:(j + 1) * 2])
        idx = []
        for i, p in enumerate(TRAINED):
            cand = np.where(strong & (best_post == i))[0]
            cand = cand[np.argsort(-Tpost[i, cand])][:12]
            idx += list(cand)
        if idx:
            im = ax.imshow(T[:, idx], aspect="auto", cmap="magma",
                           vmin=0, vmax=max(1, np.percentile(Tpost[:, idx], 98)))
            plt.colorbar(im, ax=ax, label="Hz", fraction=0.03)
        ax.set(yticks=range(4), yticklabels=PATTERNS, xlabel="cell (most selective after training)",
               title=f"Tuning of the same cells {lab} training")

    fig.savefig(out, dpi=110, bbox_inches="tight")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=int, default=10000)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--inhibition", type=float, default=C4["inhibition"])
    ap.add_argument("--no-normalize", action="store_true")
    ap.add_argument("--out", default="stage4_competition.png")
    ap.add_argument("--live", action="store_true",
                    help="open a window that plots the network while it runs")
    a = ap.parse_args()
    C4["inhibition"] = a.inhibition
    C4["normalize"] = not a.no_normalize
    run(a.cells, a.threads, a.seed, a.out, live=a.live)
    if a.live:
        import matplotlib.pyplot as plt
        plt.close("all")
        res_fig = plt.imread(a.out)
        plt.figure(figsize=(14, 10)); plt.imshow(res_fig); plt.axis("off")
        plt.title("Final results (also saved to " + a.out + ")")
        print("  Close the results window to exit.")
        plt.show()


if __name__ == "__main__":
    main()
