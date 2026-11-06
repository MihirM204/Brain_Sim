"""
Stage 2: a small cortical column of multi-compartment neurons.

- 80% excitatory pyramidal cells, 20% inhibitory basket cells
- cells placed in a cylinder (radius 200 um, depth 800 um)
- connection probability falls off with distance (Gaussian)
- axonal delay grows with distance
- each cell receives Poisson background input standing in for the rest
  of the brain
- goal: a STABLE network in the "asynchronous irregular" regime that real
  cortex sits in: low firing rates, irregular spike timing, no runaway
  excitation and no network-wide synchrony

Run:  python stage2_network.py              (500 cells, 1 s)
      python stage2_network.py --cells 2000 --tstop 2000 --threads 8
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

from cells import PyramidalCell, BasketCell

# ---------------------------------------------------------------- parameters
P = dict(
    frac_exc=0.8,
    radius=200.0, depth=800.0,          # column geometry (um) at ref_cells
    ref_cells=500,
    # peak connection probability and spatial spread (um) by pathway
    p_conn={"EE": 0.20, "EI": 0.35, "IE": 0.45, "II": 0.35},
    sigma=150.0,
    sigma_path={},                      # optional per-pathway spread, e.g. {"EE": 100}
    # synaptic weights (uS) and kinetics
    w={"EE": 0.0019, "EI": 0.0022, "IE": 0.0096, "II": 0.0064},
    tau_exc=(0.5, 3.0), tau_inh=(0.5, 8.0),
    e_exc=0.0, e_inh=-75.0,
    delay_min=0.8, axon_speed=0.3,      # ms, m/s (= um/ms * 1e-3)
    # background drive: one Poisson source per cell standing in for
    # thousands of external synapses
    bg_rate={"E": 900.0, "I": 900.0}, bg_w={"E": 0.0018, "I": 0.0009},
    warmup=200.0,                       # ms discarded from statistics
    # optional: function(seg, cell) -> (synapse, [extra objects]) used for
    # E->E synapses instead of Exp2Syn (stage 5 plugs in plastic AMPA+NMDA)
    ee_factory=None,
)


def build(n_cells, seed, threads, show=True):
    rng = np.random.default_rng(seed)
    pc = h.ParallelContext()
    pc.nthread(threads)

    n_exc = int(round(n_cells * P["frac_exc"]))
    cells = [PyramidalCell(i) if i < n_exc else BasketCell(i)
             for i in range(n_cells)]

    # positions in a cylinder. The radius grows with cell count so density
    # (and therefore inputs per cell) stays constant: adding neurons means
    # simulating a wider patch of cortex, not cramming more into one spot.
    radius = P["radius"] * np.sqrt(n_cells / P["ref_cells"])
    r = radius * np.sqrt(rng.random(n_cells))
    th = 2 * np.pi * rng.random(n_cells)
    pos = np.c_[r * np.cos(th), r * np.sin(th), P["depth"] * rng.random(n_cells)]
    for c, (x, y, z) in zip(cells, pos):
        c.set_position(x, y, z)

    # distance-dependent wiring. Distances are computed one postsynaptic cell
    # at a time: a full cells x cells table needs ~80 GB at 50,000 cells.
    kinds = np.array([c.kind for c in cells])
    idx_by_kind = {k: np.where(kinds == k)[0] for k in "EI"}
    keep = []  # NEURON objects must be kept alive
    n_syn = {"EE": 0, "EI": 0, "IE": 0, "II": 0}
    ee_ncs = []  # (post, pre, NetCon) for custom E->E synapses
    bar = progress.ProgressBar(n_cells, "wiring") if show else None
    for post_i, post in enumerate(cells):
        if bar and post_i % 50 == 0:
            bar.update(post_i, info=f"{sum(n_syn.values()):,} synapses")
        d_row = np.linalg.norm(pos - pos[post_i], axis=1)
        for pre_kind in "EI":
            path = pre_kind + post.kind
            pre_idx = idx_by_kind[pre_kind]
            pre_idx = pre_idx[pre_idx != post_i]
            sig = P["sigma_path"].get(path, P["sigma"])
            p = P["p_conn"][path] * np.exp(-d_row[pre_idx] ** 2 / (2 * sig ** 2))
            chosen = pre_idx[rng.random(len(pre_idx)) < p]
            if not len(chosen):
                continue
            targets = post.exc_targets() if pre_kind == "E" else post.inh_targets()
            tau1, tau2 = P["tau_exc"] if pre_kind == "E" else P["tau_inh"]
            erev = P["e_exc"] if pre_kind == "E" else P["e_inh"]
            # one synapse object per target location, shared by inputs
            syns = []
            custom = path == "EE" and P["ee_factory"] is not None
            for seg in targets:
                if custom:
                    s, extra = P["ee_factory"](seg, post)
                    keep.extend(extra)
                else:
                    s = h.Exp2Syn(seg)
                    s.tau1, s.tau2, s.e = tau1, tau2, erev
                syns.append(s)
            for pre_j in chosen:
                syn = syns[rng.integers(len(syns))]
                nc = h.NetCon(cells[pre_j].soma(0.5)._ref_v, syn,
                              sec=cells[pre_j].soma)
                nc.threshold = -20
                nc.weight[0] = P["w"][path] * rng.lognormal(0, 0.3)
                nc.delay = P["delay_min"] + d_row[pre_j] / (P["axon_speed"] * 1e3)
                keep.append(nc)
                if custom:
                    ee_ncs.append((post_i, pre_j, nc))
            keep.extend(syns)
            n_syn[path] += len(chosen)

    if bar:
        bar.close(f"{sum(n_syn.values()):,} synapses")

    # background Poisson drive
    for c in cells:
        stim = h.NetStim()
        stim.interval = 1000.0 / P["bg_rate"][c.kind]
        stim.number, stim.start, stim.noise = 1e9, 0, 1
        stim.noiseFromRandom123(c.gid, seed, 0)  # independent, thread-safe stream
        syn = h.Exp2Syn(c.exc_targets()[0])
        syn.tau1, syn.tau2, syn.e = *P["tau_exc"], P["e_exc"]
        nc = h.NetCon(stim, syn)
        nc.weight[0] = P["bg_w"][c.kind]
        nc.delay = 0.1
        keep += [stim, syn, nc]

    # recording
    spk_t, spk_id = h.Vector(), h.Vector()
    for c in cells:
        det = c.spike_detector()
        det.record(spk_t, spk_id, c.gid)
        keep.append(det)
    v_rec = {"E": h.Vector().record(cells[0].soma(0.5)._ref_v),
             "I": h.Vector().record(cells[n_exc].soma(0.5)._ref_v)}
    t_rec = h.Vector().record(h._ref_t)

    return dict(cells=cells, kinds=kinds, n_exc=n_exc, n_syn=n_syn, pos=pos, rng=rng,
                ee_ncs=ee_ncs,
                spk_t=spk_t, spk_id=spk_id, v_rec=v_rec, t_rec=t_rec,
                keep=keep, pc=pc)


def analyse(net, tstop):
    t = net["spk_t"].as_numpy().copy()
    ids = net["spk_id"].as_numpy().astype(int)
    kinds, n = net["kinds"], len(net["kinds"])
    win = (tstop - P["warmup"]) / 1000.0
    m = t >= P["warmup"]
    t_s, id_s = t[m], ids[m]

    rates = np.bincount(id_s, minlength=n) / win
    cvs = []
    for i in range(n):
        st = t_s[id_s == i]
        if len(st) >= 4:
            isi = np.diff(st)
            cvs.append(isi.std() / isi.mean())
    cvs = np.array(cvs)

    # synchrony: variance of population spike count vs. that expected
    # from independent cells (chi ~ 0 asynchronous, ~1 fully synchronous)
    bins = np.arange(P["warmup"], tstop + 5, 5.0)
    counts = np.array([np.histogram(t_s[id_s == i], bins)[0] for i in range(n)])
    pop = counts.mean(0)
    indiv = counts.var(1).mean()
    chi = np.sqrt(pop.var() / indiv) if indiv > 0 else np.nan

    stats = dict(
        rate_E=rates[kinds == "E"].mean(), rate_I=rates[kinds == "I"].mean(),
        silent_E=np.mean(rates[kinds == "E"] == 0),
        cv_median=np.median(cvs) if len(cvs) else np.nan,
        chi=chi, n_spikes=len(t),
    )
    return stats, rates, cvs, (t, ids)


def plot(net, stats, rates, cvs, spikes, tstop, fname):
    t, ids = spikes
    kinds, n_exc = net["kinds"], net["n_exc"]
    fig = plt.figure(figsize=(14, 9))
    gs = fig.add_gridspec(3, 3, height_ratios=[2.2, 1, 1.2], hspace=0.45, wspace=0.3)

    ax = fig.add_subplot(gs[0, :])
    e = ids < n_exc
    ax.scatter(t[e], ids[e], s=1, c="#c0392b", lw=0, label="excitatory")
    ax.scatter(t[~e], ids[~e], s=1, c="#2471a3", lw=0, label="inhibitory")
    ax.axvspan(0, P["warmup"], color="gray", alpha=0.12)
    ax.set(xlim=(0, tstop), ylabel="cell id",
           title=f"Spike raster - {len(kinds)} multi-compartment neurons "
                 f"(grey = warm-up, excluded from stats)")
    ax.legend(markerscale=8, loc="upper right", fontsize=8)

    ax = fig.add_subplot(gs[1, :])
    bins = np.arange(0, tstop + 5, 5)
    for k, col in (("E", "#c0392b"), ("I", "#2471a3")):
        sel = np.isin(ids, np.where(kinds == k)[0])
        cnt = np.histogram(t[sel], bins)[0]
        ax.plot(bins[:-1], cnt / (np.sum(kinds == k) * 0.005), c=col, lw=1, label=k)
    ax.set(xlim=(0, tstop), xlabel="time (ms)", ylabel="population rate (Hz)")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[2, 0])
    ax.hist(rates[kinds == "E"], bins=30, color="#c0392b", alpha=0.7, label="E")
    ax.hist(rates[kinds == "I"], bins=30, color="#2471a3", alpha=0.7, label="I")
    ax.set(xlabel="firing rate (Hz)", ylabel="cells", title="Rate distribution")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[2, 1])
    ax.hist(cvs, bins=30, color="gray")
    ax.axvline(1, ls="--", c="k", lw=0.8)
    ax.set(xlabel="CV of inter-spike intervals",
           title=f"Irregularity (median {stats['cv_median']:.2f})")

    ax = fig.add_subplot(gs[2, 2])
    tt = net["t_rec"].as_numpy()
    for k, col in (("E", "#c0392b"), ("I", "#2471a3")):
        ax.plot(tt, net["v_rec"][k].as_numpy(), c=col, lw=0.6, label=k)
    ax.set(xlim=(P["warmup"], P["warmup"] + 300), xlabel="time (ms)",
           ylabel="soma V (mV)", title="Example cells")
    ax.legend(fontsize=8)

    fig.savefig(fname, dpi=120, bbox_inches="tight")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=int, default=500)
    ap.add_argument("--tstop", type=float, default=1000.0)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="stage2_network.png")
    a = ap.parse_args()

    t0 = time.perf_counter()
    net = build(a.cells, a.seed, a.threads)
    t_build = time.perf_counter() - t0
    comp = sum(c.n_compartments() for c in net["cells"])
    print(f"{a.cells} cells, {comp:,} compartments, "
          f"synapses: {net['n_syn']} (total {sum(net['n_syn'].values()):,})")
    print(f"built in {t_build:.1f} s")

    h.dt = 0.025
    t0 = time.perf_counter()
    h.finitialize(-65)
    bar = progress.ProgressBar(a.tstop, "simulating")
    chunk, n_exc = 50.0, net["n_exc"]
    while h.t < a.tstop - 1e-9:
        t_start, n_before = h.t, len(net["spk_t"])
        h.continuerun(min(h.t + chunk, a.tstop))
        new = net["spk_id"].as_numpy()[n_before:]
        rate = np.sum(new < n_exc) / n_exc / ((h.t - t_start) / 1000)
        bar.update(h.t, info=f"t={h.t:.0f}/{a.tstop:.0f} ms  E rate {rate:4.1f} Hz")
    bar.close()
    t_run = time.perf_counter() - t0
    print(f"simulated {a.tstop:.0f} ms in {t_run:.1f} s wall clock "
          f"({a.threads} threads)")

    stats, rates, cvs, spikes = analyse(net, a.tstop)
    print("\nHealth check (target ranges from cortical recordings):")
    checks = [
        ("mean E rate (Hz)", stats["rate_E"], 0.5, 15),
        ("mean I rate (Hz)", stats["rate_I"], 2, 50),
        ("median ISI CV", stats["cv_median"], 0.6, 1.5),
        ("synchrony chi", stats["chi"], 0, 0.3),
    ]
    for name, val, lo, hi in checks:
        ok = "OK " if lo <= val <= hi else "OUT"
        print(f"  [{ok}] {name:<18} {val:7.2f}   target {lo}-{hi}")
    print(f"  silent E cells: {stats['silent_E']:.0%}")

    plot(net, stats, rates, cvs, spikes, a.tstop, a.out)
    print(f"\nSaved {a.out}")


if __name__ == "__main__":
    main()
