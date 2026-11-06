"""
Stage 3: teach the column to recognise a pattern with STDP.

Setup
- The stage 2 column (default 2,000 cells), unchanged and still plastic-free
  internally, so it stays stable.
- An input layer of 200 afferent fibres. Each excitatory cell receives
  ~20 of them on its basal dendrites through STDP synapses (mod/stdpsyn.mod).
  Inhibitory cells get the same input through fixed synapses
  (feed-forward inhibition, as in real cortex).
- The 200 fibres are split into 4 groups of 50. A "pattern" means one group
  fires at 40 Hz for 100 ms while the rest idle at 2 Hz.
  "Noise" means every fibre fires at 11 Hz: the same number of input spikes
  as a pattern, but no structure.

Protocol
  1. Pre-test   learning frozen; present A, B and noise, 5 times each
  2. Training   learning on;     present pattern A 30 times
  3. Post-test  learning frozen; same as pre-test
Success = after training, cells respond more to A than to B (an equally
strong pattern the network never trained on) and to noise, and the network
stays stable.

Run (once):  nrnivmodl mod            # compiles the STDP synapse
Then:        python stage3_learning.py --threads 8
             python stage3_learning.py --cells 500 --threads 8   # quicker
"""
import argparse
import os
import time

import progress  # noqa: F401  (must come before neuron: silences DISPLAY warning)
import matplotlib
matplotlib.use(os.environ.get("BRAINSIM_BACKEND", "Agg"))
import matplotlib.pyplot as plt
import numpy as np
from neuron import h

import stage2_network as s2

if not hasattr(h, "STDPSyn"):
    raise SystemExit("STDPSyn not found: run `nrnivmodl mod` in this folder first.")

IN = dict(
    n_inputs=200, n_groups=4, p_in=0.10,
    rate_on=40.0, rate_off=2.0, rate_noise=11.0,
    stim_ms=100.0, gap_ms=100.0,
    reps_test=5, reps_train=30,
    w_init=0.0040, w_max=0.0100,         # uS, input -> E (plastic)
    w_inI=0.0015,                         # uS, input -> I (fixed)
    # balanced STDP (Song, Miller & Abbott 2000): equal windows, depression
    # slightly stronger, so uncorrelated inputs drift down and only inputs
    # that actually cause spikes grow
    Aplus=0.05, Aminus=0.0525, tau_plus=20.0, tau_minus=20.0,
    # optional function(cell) -> per-fibre connection probability (array of
    # n_inputs); stage 5 uses it for a topographic map. None = uniform p_in.
    src_prob=None,
)


def add_inputs(net):
    rng = net["rng"]
    cells, kinds = net["cells"], net["kinds"]
    keep = net["keep"]

    # each afferent fibre is an IntFire1 "relay" we trigger at chosen times
    relays, triggers = [], []
    for _ in range(IN["n_inputs"]):
        r = h.IntFire1()
        r.tau, r.refrac = 1.0, 0.5
        trig = h.NetCon(None, r)
        trig.weight[0] = 2.0      # > threshold: relay fires immediately
        relays.append(r)
        triggers.append(trig)
    keep += relays + triggers

    plastic = []        # (post cell index, input index, NetCon)
    stdp_syns = []
    for ci, c in enumerate(cells):
        prob = IN["src_prob"](c) if IN["src_prob"] is not None else IN["p_in"]
        src = np.where(rng.random(IN["n_inputs"]) < prob)[0]
        if not len(src):
            continue
        if c.kind == "E":
            syns = []
            for seg in c.exc_targets()[:3]:            # basal dendrites
                s = h.STDPSyn(seg)
                s.tau1, s.tau2 = s2.P["tau_exc"]
                s.wmax = IN["w_max"]
                s.Aplus, s.Aminus = IN["Aplus"], IN["Aminus"]
                s.tau_plus, s.tau_minus = IN["tau_plus"], IN["tau_minus"]
                # post-synaptic spikes back-propagate to the synapse
                bp = h.NetCon(c.soma(0.5)._ref_v, s, sec=c.soma)
                bp.threshold, bp.delay, bp.weight[0] = -20, 0.5, -1
                syns.append(s)
                keep.append(bp)
            stdp_syns += syns
            for k in src:
                nc = h.NetCon(relays[k], syns[rng.integers(len(syns))])
                nc.weight[0] = IN["w_init"] * rng.lognormal(0, 0.2)
                nc.delay = 2.0
                plastic.append((ci, k, nc))
                keep.append(nc)
        else:
            s = h.Exp2Syn(c.exc_targets()[0])
            s.tau1, s.tau2 = s2.P["tau_exc"]
            for k in src:
                nc = h.NetCon(relays[k], s)
                nc.weight[0], nc.delay = IN["w_inI"], 2.0
                keep.append(nc)
            keep.append(s)
    net.update(relays=relays, triggers=triggers, plastic=plastic,
               stdp_syns=stdp_syns)


def make_protocol(rng):
    """List of (phase, stimulus, onset_ms)."""
    trial = IN["stim_ms"] + IN["gap_ms"]
    proto, t = [], 200.0                         # 200 ms settle
    for phase, stims in (("pre", ["A", "B", "noise"] * IN["reps_test"]),
                         ("train", ["A"] * IN["reps_train"]),
                         ("post", ["A", "B", "noise"] * IN["reps_test"])):
        if phase != "train":
            stims = list(rng.permutation(stims))
        for s in stims:
            proto.append((phase, s, t))
            t += trial
    return proto, t


def input_spike_times(proto, tstop, rng):
    """Poisson spike times for every fibre, following the protocol."""
    n, g = IN["n_inputs"], IN["n_inputs"] // IN["n_groups"]
    group_of = {"A": 0, "B": 1}
    times = [[] for _ in range(n)]
    # piecewise-constant rate per fibre
    edges = [0.0]
    rates = [np.full(n, IN["rate_off"])]
    for _, stim, t0 in proto:
        r = np.full(n, IN["rate_off"])
        if stim == "noise":
            r[:] = IN["rate_noise"]
        else:
            k = group_of[stim]
            r[k * g:(k + 1) * g] = IN["rate_on"]
        edges += [t0, t0 + IN["stim_ms"]]
        rates += [r, np.full(n, IN["rate_off"])]
    edges.append(tstop)
    for (a, b), r in zip(zip(edges[:-1], edges[1:]), rates):
        for i in range(n):
            k = rng.poisson(r[i] * (b - a) / 1000.0)
            times[i].extend(np.sort(rng.uniform(a, b, k)))
    return times


def set_learning(net, on):
    for s in net["stdp_syns"]:
        s.learn = 1 if on else 0


def weights_by_group(net):
    g = IN["n_inputs"] // IN["n_groups"]
    out = {k: [] for k in range(IN["n_groups"])}
    for _, k, nc in net["plastic"]:
        out[k // g].append(nc.weight[1])
    return {k: np.array(v) for k, v in out.items()}


def responses(net, proto, spk_t, spk_id, phase):
    """Spike count of every E cell in each stimulus window of a phase."""
    n_exc = net["n_exc"]
    res = {"A": [], "B": [], "noise": []}
    for ph, stim, t0 in proto:
        if ph != phase:
            continue
        m = (spk_t >= t0) & (spk_t < t0 + IN["stim_ms"]) & (spk_id < n_exc)
        res[stim].append(np.bincount(spk_id[m], minlength=n_exc))
    # mean rate (Hz) per cell
    return {k: np.mean(v, 0) / (IN["stim_ms"] / 1000) for k, v in res.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=int, default=2000)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="stage3_learning.png")
    a = ap.parse_args()

    t0 = time.perf_counter()
    net = s2.build(a.cells, a.seed, a.threads)
    add_inputs(net)
    rng = net["rng"]
    proto, tstop = make_protocol(rng)
    in_times = input_spike_times(proto, tstop, rng)
    comp = sum(c.n_compartments() for c in net["cells"])
    n_rec = sum(net["n_syn"].values())
    print(f"{a.cells} cells, {comp:,} compartments, {n_rec:,} recurrent synapses, "
          f"{len(net['plastic']):,} plastic input synapses")
    print(f"built in {time.perf_counter() - t0:.1f} s; protocol {tstop / 1000:.1f} s "
          f"of simulated time")

    # record relay spikes (input raster) as well
    in_t, in_id = h.Vector(), h.Vector()
    for i, r in enumerate(net["relays"]):
        nc = h.NetCon(r, None)
        nc.record(in_t, in_id, i)
        net["keep"].append(nc)

    h.dt = 0.025
    h.finitialize(-65)
    for trig, ts in zip(net["triggers"], in_times):
        for t in ts:
            trig.event(t)

    w_before = weights_by_group(net)
    bar = progress.ProgressBar(tstop, "simulating")
    trial = IN["stim_ms"] + IN["gap_ms"]
    n_exc = net["n_exc"]
    for i, (phase, stim, t_on) in enumerate(proto):
        set_learning(net, phase == "train")
        n_before = len(net["spk_t"])
        h.continuerun(t_on + trial)
        new = net["spk_id"].as_numpy()[n_before:]
        rate = np.sum(new < n_exc) / n_exc / (trial / 1000)
        bar.update(h.t, phase=phase,
                   info=f"trial {i + 1}/{len(proto)}  E rate {rate:4.1f} Hz")
        if phase == "train" and (i + 1 == len(proto) or proto[i + 1][0] != "train"):
            w_after = weights_by_group(net)
    h.continuerun(tstop)
    bar.close()

    spk_t = net["spk_t"].as_numpy().copy()
    spk_id = net["spk_id"].as_numpy().astype(int)
    pre = responses(net, proto, spk_t, spk_id, "pre")
    post = responses(net, proto, spk_t, spk_id, "post")

    # cells that respond to the inputs at all (others never see the pattern)
    resp = (pre["A"] + pre["B"] + post["A"] + post["B"]) > 0
    def sel(r):
        return np.mean(r["A"][resp] - r["B"][resp])
    kinds = net["kinds"]
    win_rate = lambda ph: np.mean(
        [np.sum((spk_t >= t + IN["stim_ms"]) & (spk_t < t + IN["stim_ms"] + IN["gap_ms"])
                & (spk_id < net["n_exc"])) for p, _, t in proto if p == ph]
    ) / net["n_exc"] / (IN["gap_ms"] / 1000)

    print("\nResults (mean E-cell rate during stimulus, Hz)")
    print(f"{'':12}{'pattern A':>11}{'pattern B':>11}{'noise':>9}{'A - B':>9}")
    for name, r in (("before", pre), ("after", post)):
        print(f"{name:12}{r['A'].mean():11.2f}{r['B'].mean():11.2f}"
              f"{r['noise'].mean():9.2f}{r['A'].mean() - r['B'].mean():9.2f}")
    print(f"\nInput weights (uS)  before -> after training")
    for k, name in enumerate(["A (trained)", "B", "C", "D"]):
        print(f"  group {name:<12} {w_before[k].mean():.4f} -> {w_after[k].mean():.4f}")
    print(f"\nStability: spontaneous E rate between stimuli  "
          f"before {win_rate('pre'):.2f} Hz, after {win_rate('post'):.2f} Hz")
    gain = (post["A"].mean() - post["B"].mean()) - (pre["A"].mean() - pre["B"].mean())
    print("LEARNED" if gain > 0.5 and post["A"].mean() > post["noise"].mean()
          else "NO CLEAR LEARNING", f"(A-B preference changed by {gain:+.2f} Hz)")

    # ------------------------------------------------------------ figure
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.6, 1, 1.1], hspace=0.5, wspace=0.32)
    colors = {"A": "#c0392b", "B": "#2471a3", "noise": "#7f8c8d"}

    ax = fig.add_subplot(gs[0, :])
    st = net["n_exc"]
    m = spk_id < st
    step = max(1, st // 600)          # thin the raster for big networks
    sel_cells = (spk_id % step == 0) & m
    ax.scatter(spk_t[sel_cells] / 1000, spk_id[sel_cells], s=0.6, c="k", lw=0)
    for ph, stim, t in proto:
        ax.axvspan(t / 1000, (t + IN["stim_ms"]) / 1000, color=colors[stim], alpha=0.18, lw=0)
    for ph in ("pre", "train", "post"):
        ts = [t for p, _, t in proto if p == ph]
        ax.text(np.mean(ts) / 1000, st * 1.02, ph.replace("pre", "pre-test")
                .replace("post", "post-test").replace("train", "training on pattern A"),
                ha="center", fontsize=9)
    ax.set(xlim=(0, tstop / 1000), ylim=(0, st * 1.08), xlabel="time (s)",
           ylabel="excitatory cell",
           title=f"Excitatory spikes, {a.cells} cells (shading: red = A, blue = B, grey = noise)")

    ax = fig.add_subplot(gs[1, 0])
    x = np.arange(3)
    for j, (name, r) in enumerate((("before", pre), ("after", post))):
        ax.bar(x + (j - 0.5) * 0.38, [r[k].mean() for k in ("A", "B", "noise")],
               0.36, label=name, color=["#bbb", "#333"][j])
    ax.set(xticks=x, xticklabels=["pattern A\n(trained)", "pattern B", "noise"],
           ylabel="mean E rate during stimulus (Hz)", title="Network response")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[1, 1])
    ax.scatter(pre["A"][resp] - pre["B"][resp], post["A"][resp] - post["B"][resp],
               s=5, alpha=0.5, c="#c0392b", lw=0)
    lim = np.abs(np.r_[pre["A"] - pre["B"], post["A"] - post["B"]]).max() + 1
    ax.plot([-lim, lim], [-lim, lim], "k--", lw=0.7)
    ax.axhline(0, c="gray", lw=0.5); ax.axvline(0, c="gray", lw=0.5)
    ax.set(xlim=(-lim, lim), ylim=(-lim, lim), xlabel="A − B before (Hz)",
           ylabel="A − B after (Hz)", title="Per-cell preference for A")

    ax = fig.add_subplot(gs[1, 2])
    bins = np.linspace(0, IN["w_max"], 30)
    ax.hist(w_after[0], bins, alpha=0.7, color=colors["A"], label="from group A")
    ax.hist(np.concatenate([w_after[k] for k in (1, 2, 3)]), bins, alpha=0.5,
            color="#555", label="other groups")
    ax.axvline(IN["w_init"], ls="--", c="k", lw=0.7)
    ax.set(xlabel="input weight after training (uS)", ylabel="synapses",
           title="Learned weights (dashed = start)")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[2, :])
    it, iid = in_t.as_numpy(), in_id.as_numpy()
    ax.scatter(it / 1000, iid, s=0.3, c="k", lw=0)
    g = IN["n_inputs"] // IN["n_groups"]
    for k, lab in enumerate("ABCD"):
        ax.text(tstop / 1000 * 1.005, k * g + g / 2, lab, va="center", fontsize=9)
    ax.set(xlim=(0, tstop / 1000), xlabel="time (s)", ylabel="input fibre",
           title="Input layer (groups A-D of 50 fibres each)")

    fig.savefig(a.out, dpi=115, bbox_inches="tight")
    print(f"Saved {a.out}")


if __name__ == "__main__":
    main()
