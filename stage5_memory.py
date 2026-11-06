"""
Stage 5: working memory - holding a pattern after the input is gone.

What is new compared with stage 4
- Excitatory -> excitatory synapses now learn too (same STDP rule), so cells
  that fire together for a pattern wire up into a mutually exciting group:
  a cell assembly.
- Those synapses have a slow NMDA component (mod/ampanmda.mod) as well as
  fast AMPA. NMDA current lasts ~100 ms and is strongest in cells that are
  already active, which is what lets an assembly keep itself going.
- Recurrent weights are normalized per cell (fixed budget), like the input
  weights, so assemblies form by redistributing strength, not by runaway
  growth.

Task
  pre-test   memory trials for A, B, C, D (learning frozen)
  training   patterns A, B, C presented repeatedly (learning on)
  post-test  memory trials again
A memory trial: cue (100 ms) -> delay (1 s, no input) -> reset -> pause.
The reset is a brief burst of inhibition onto the excitatory cells, a
stand-in for the signal that clears working memory when no longer needed.

Success
- After training, the cued pattern's assembly keeps firing through the
  delay while the other assemblies stay quiet.
- The cued pattern can be decoded from delay activity alone.
- Untrained pattern D does not persist; nothing ignites on its own.

Run (once):  nrnivmodl mod
Then:        python stage5_memory.py --cells 2000 --threads 10 [--live]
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
import stage4_competition as s4

if not hasattr(h, "AmpaNmdaSTDP"):
    raise SystemExit("AmpaNmdaSTDP not found: run `nrnivmodl mod` in this folder first.")

PATTERNS, TRAINED, COLORS = s4.PATTERNS, s4.TRAINED, s4.COLORS

C5 = dict(
    # --- recurrent NMDA ---------------------------------------------------
    nmda_ratio=2.0,           # NMDA : AMPA peak conductance per synapse
    nmda_sat=0.3,             # NMDA saturation per connection (0 = off)
    # --- geometry: local excitation, broad inhibition ----------------------
    # E->E connections are dense and local (spread ee_sigma), inhibition
    # reaches further (ie_sigma): neighbouring cells support each other,
    # distant groups suppress each other.
    ee_p=1.0, ee_sigma=100.0, ie_sigma=250.0,
    # mean recurrent drive per cell is held at that of the 800-cell network
    # earlier rounds were tuned on (60.4 inputs of w_ref), whatever the size
    ee_indegree_ref=60.4, ee_w_ref=0.0019 / 3,
    ei_gain=1.0,              # multiplier on E->I weights (feedback strength)
    ie_gain=3.0,              # multiplier on I->E weights (lateral inhibition)
    # background input to excitatory cells (stand-in for the rest of the
    # brain). Lower = quieter resting state, further from accidental ignition.
    bg_scale=0.55,
    # how bumpy that background is, at the same average drive: 1 = one big
    # random kick per event (stages 2-4), 0.5 = 4x as many kicks, each 1/4 as
    # large (halves the fluctuations). Real neurons get thousands of small
    # inputs, so smoother is closer to biology, and big kicks are what tip a
    # strongly wired assembly into switching itself on.
    bg_noise=0.35,
    # --- topographic input map ----------------------------------------------
    # Each pattern's fibres target a blob of neighbouring cells, so the cells
    # that will form an assembly share many local connections. Blob size
    # scales with the column: larger networks give cleaner assemblies.
    map_sigma=0.30,           # blob radius as a fraction of column radius
    p_hi=0.30, p_lo=0.02,     # input connection prob. at blob centre / far away
    # --- recurrent learning ---------------------------------------------------
    ee_wmax_factor=5.0,       # recurrent weights may grow to 5x the start
    # step per spike pair = A * wmax = 0.1 x starting weight
    ee_Aplus=0.02, ee_Aminus=0.021,
    ee_normalize=True,
    # --- task ---------------------------------------------------------------
    reps_pre=1, reps_post=3, reps_train=15,
    cue_ms=100.0, delay_ms=1000.0, reset_ms=150.0, pause_ms=250.0,
    # reset: burst to inhibitory cells, longer than NMDA's ~100 ms decay so
    # it can quench an assembly that is holding itself on
    reset_rate=400.0, reset_w=0.1,
    settle_ms=600.0, settle_reset=(100.0, 250.0),  # first cue at 600 ms
    early=(50.0, 350.0),              # windows after cue offset (ms)
    late=(600.0, 1000.0),
)

PARAMS_FILE = "memory_params.json"


def load_params(path=PARAMS_FILE, verbose=True):
    """Apply settings found by probe_memory.py, if that file exists."""
    import json
    if os.path.exists(path):
        with open(path) as f:
            found = json.load(f)
        C5.update({k: v for k, v in found.items() if k in C5 or k == "required_share"})
        if verbose:
            print(f"Using tuned settings from {path}: " +
                  ", ".join(f"{k}={v}" for k, v in found.items() if k in C5))
        return found
    return None


# ------------------------------------------------------------------ build
def ee_factory_maker(store, w0):
    def factory(seg, cell):
        s = h.AmpaNmdaSTDP(seg)
        s.nmda_ratio = C5["nmda_ratio"]
        s.nmda_sat = C5["nmda_sat"]
        s.wmax = w0 * C5["ee_wmax_factor"]
        s.Aplus, s.Aminus = C5["ee_Aplus"], C5["ee_Aminus"]
        s.learn = 0
        bp = h.NetCon(cell.soma(0.5)._ref_v, s, sec=cell.soma)
        bp.threshold, bp.delay, bp.weight[0] = -20, 0.5, -1
        store.append(s)
        return s, [bp]
    return factory


def blob_layout(n_cells):
    """Centres (x, y) of the 4 pattern blobs and their radius, in um."""
    R = s2.P["radius"] * np.sqrt(n_cells / s2.P["ref_cells"])
    ang = np.deg2rad([45, 135, 225, 315])
    centres = 0.5 * R * np.c_[np.cos(ang), np.sin(ang)]
    return centres, C5["map_sigma"] * R


def expected_indegree(n_cells, sigma, samples=3000, seed=0):
    """Relative number of partners a cell has with Gaussian spread sigma in
    this column (Monte Carlo, independent of the network's own randomness)."""
    rng = np.random.default_rng(seed)
    R = s2.P["radius"] * np.sqrt(n_cells / s2.P["ref_cells"])
    r = R * np.sqrt(rng.random(samples)); th = 2 * np.pi * rng.random(samples)
    pts = np.c_[r * np.cos(th), r * np.sin(th), s2.P["depth"] * rng.random(samples)]
    post = pts[:300]
    d2 = ((post[:, None, :] - pts[None]) ** 2).sum(-1)
    return np.exp(-d2 / (2 * sigma ** 2)).sum(1).mean()


def build(n_cells, seed, threads, show=True):
    ee_syns = []
    # keep total inhibition per cell at the stage 2-4 level when its spread
    # changes: wider reach = more, weaker inhibitory synapses
    ie_norm = (expected_indegree(n_cells, s2.P["sigma"])
               / expected_indegree(n_cells, C5["ie_sigma"]))
    centres, msig = blob_layout(n_cells)
    G = s3.IN["n_inputs"] // len(PATTERNS)

    def src_prob(cell):
        d2 = ((centres - [cell.x, cell.y]) ** 2).sum(1)
        pk = C5["p_lo"] + (C5["p_hi"] - C5["p_lo"]) * np.exp(-d2 / (2 * msig ** 2))
        return np.repeat(pk, G)

    saved = dict(p=dict(s2.P["p_conn"]), w=dict(s2.P["w"]), sp=dict(s2.P["sigma_path"]),
                 inh=s4.C4["inhibition"])
    s2.P["p_conn"]["EE"] = C5["ee_p"]
    s2.P["sigma_path"].update(EE=C5["ee_sigma"], IE=C5["ie_sigma"])
    s2.P["w"]["EE"] = C5["ee_w_ref"]
    s2.P["w"]["EI"] = saved["w"]["EI"] * C5["ei_gain"]
    s2.P["w"]["IE"] = saved["w"]["IE"] * ie_norm
    saved["bg"], saved["bg_rate"] = dict(s2.P["bg_w"]), dict(s2.P["bg_rate"])
    s2.P["bg_w"]["E"] = saved["bg"]["E"] * C5["bg_scale"] * C5["bg_noise"] ** 2
    s2.P["bg_rate"]["E"] = saved["bg_rate"]["E"] / C5["bg_noise"] ** 2
    s4.C4["inhibition"] = C5["ie_gain"]
    s2.P["ee_factory"] = ee_factory_maker(ee_syns, C5["ee_w_ref"])
    s3.IN["src_prob"] = src_prob
    try:
        net = s4.build_all(n_cells, seed, threads, show)
    finally:
        s2.P["ee_factory"] = None
        s3.IN["src_prob"] = None
        s2.P["p_conn"].update(saved["p"]); s2.P["w"].update(saved["w"])
        s2.P["sigma_path"].clear(); s2.P["sigma_path"].update(saved["sp"])
        s4.C4["inhibition"] = saved["inh"]
        s2.P["bg_w"].update(saved["bg"]); s2.P["bg_rate"].update(saved["bg_rate"])

    k = len(net["ee_ncs"]) / net["n_exc"]          # mean recurrent inputs per E cell
    scale = C5["ee_indegree_ref"] / k
    for _, _, nc in net["ee_ncs"]:
        nc.weight[0] *= scale
    for syn in ee_syns:
        syn.wmax *= scale
    net["ee_wmax"] = C5["ee_w_ref"] * C5["ee_wmax_factor"] * scale
    net["ee_indegree"], net["ee_scale"], net["ie_norm"] = k, scale, ie_norm
    net["ee_syns"] = ee_syns
    by_post = {}
    for post, pre, nc in net["ee_ncs"]:
        by_post.setdefault(post, []).append(nc)
    net["ee_by_post"] = by_post
    net["ee_budget"] = {p: sum(nc.weight[0] for nc in ncs) for p, ncs in by_post.items()}

    # geometric blob membership (cells within one blob radius of a centre)
    xy = net["pos"][:net["n_exc"], :2]
    d = np.sqrt(((xy[:, None, :] - centres[None]) ** 2).sum(-1))
    net["blob"] = np.where(d.min(1) < msig, d.argmin(1), -1)
    net["blob_centres"], net["blob_radius"] = centres, msig

    # reset signal: one relay that delivers inhibition straight onto every
    # excitatory cell's soma (a global "clear working memory" signal).
    # Routing it through the basket cells failed: driven that hard, these
    # Hodgkin-Huxley cells go into depolarisation block and stop firing.
    relay = h.IntFire1(); relay.tau, relay.refrac = 1.0, 0.5
    trig = h.NetCon(None, relay); trig.weight[0] = 2.0
    for c in net["cells"]:
        if c.kind != "E":
            continue
        syn = h.Exp2Syn(c.inh_targets()[0])
        syn.tau1, syn.tau2 = s2.P["tau_inh"]
        syn.e = s2.P["e_inh"]
        nc = h.NetCon(relay, syn); nc.weight[0], nc.delay = C5["reset_w"], 0.5
        net["keep"] += [syn, nc]
    net["keep"] += [relay, trig]
    net["reset_trigger"] = trig
    return net


def set_learning(net, on):
    s3.set_learning(net, on)
    for s in net["ee_syns"]:
        s.learn = 1 if on else 0


def normalize_ee(net):
    wmax = net["ee_wmax"]
    for post, ncs in net["ee_by_post"].items():
        w = np.array([nc.weight[1] for nc in ncs])
        tot = w.sum()
        if tot > 0:
            w = np.minimum(w * (net["ee_budget"][post] / tot), wmax)
            for nc, wi in zip(ncs, w):
                nc.weight[1] = wi


# --------------------------------------------------------------- protocol
def make_protocol(rng):
    """(phase, pattern, onset, kind) with kind 'memory' or 'train'."""
    proto, t = [], C5["settle_ms"]
    mem_len = C5["cue_ms"] + C5["delay_ms"] + C5["reset_ms"] + C5["pause_ms"]
    tr_len = s3.IN["stim_ms"] + s3.IN["gap_ms"]
    for phase, stims, kind, step in (
            ("pre", PATTERNS * C5["reps_pre"], "memory", mem_len),
            ("train", TRAINED * C5["reps_train"], "train", tr_len),
            ("post", PATTERNS * C5["reps_post"], "memory", mem_len)):
        for s in rng.permutation(stims):
            proto.append((phase, str(s), t, kind))
            t += step
    return proto, t


def schedule(net, proto, tstop, rng):
    s3.IN["stim_ms"] = C5["cue_ms"]  # cue and training stimuli share a length
    times = s4.input_spike_times([(p, s, t) for p, s, t, _ in proto], tstop, rng)
    for trig, ts in zip(net["triggers"], times):
        for t in ts:
            trig.event(t)
    isi = 1000.0 / C5["reset_rate"]
    # one reset while the network settles: when a simulation starts, every
    # cell begins at the same voltage and the network fires one synchronised
    # burst, which can switch an assembly on before any cue. Clearing it gives
    # every run a quiet starting point.
    a, b = C5["settle_reset"]
    for t in np.arange(a, b, isi):
        net["reset_trigger"].event(t)
    for _, _, t0, kind in proto:
        if kind == "memory":
            start = t0 + C5["cue_ms"] + C5["delay_ms"]
            for t in np.arange(start, start + C5["reset_ms"], isi):
                net["reset_trigger"].event(t)


# --------------------------------------------------------------- analysis
def counts(spk_t, spk_id, n_exc, a, b):
    m = (spk_t >= a) & (spk_t < b) & (spk_id < n_exc)
    return np.bincount(spk_id[m], minlength=n_exc)


def analyse(net, proto, spk_t, spk_id):
    n_exc = net["n_exc"]
    off = C5["cue_ms"]
    out = {}
    for ph in ("pre", "post"):
        trials = [(s, t) for p, s, t, k in proto if p == ph and k == "memory"]
        cue = np.array([counts(spk_t, spk_id, n_exc, t, t + off) for _, t in trials], float)
        late = np.array([counts(spk_t, spk_id, n_exc, t + off + C5["late"][0],
                                t + off + C5["late"][1]) for _, t in trials], float)
        early = np.array([counts(spk_t, spk_id, n_exc, t + off + C5["early"][0],
                                 t + off + C5["early"][1]) for _, t in trials], float)
        base = np.array([counts(spk_t, spk_id, n_exc, t - 200, t) for _, t in trials], float)
        out[ph] = dict(labels=np.array([s for s, _ in trials]), onsets=[t for _, t in trials],
                       cue=cue / (off / 1000),
                       early=early / ((C5["early"][1] - C5["early"][0]) / 1000),
                       late=late / ((C5["late"][1] - C5["late"][0]) / 1000),
                       base=base / 0.2)

    # assemblies: cells strongly selective in their post-test cue response
    post = out["post"]
    T = np.array([post["cue"][post["labels"] == p].mean(0) for p in PATTERNS])
    best, si, ratio = s4.selectivity(T)
    member = np.where((T.max(0) > 0) & (ratio >= 2.0), best, -1)
    out["member"] = member
    out["tuning"] = T

    def assembly_rates(d):
        """mean late/early-delay rate of the cued vs the other assemblies"""
        res = {}
        for i, p in enumerate(PATTERNS):
            tr = d["labels"] == p
            own = member == i
            oth = (member >= 0) & (member != i)
            if not tr.any() or not own.any():
                res[p] = dict(own_late=np.nan, other_late=np.nan, own_early=np.nan,
                              other_early=np.nan, base=np.nan)
                continue
            res[p] = dict(own_late=d["late"][tr][:, own].mean(),
                          other_late=d["late"][tr][:, oth].mean() if oth.any() else np.nan,
                          own_early=d["early"][tr][:, own].mean(),
                          other_early=d["early"][tr][:, oth].mean() if oth.any() else np.nan,
                          base=d["base"][tr][:, member >= 0].mean())
        return res
    out["asm_pre"] = assembly_rates(out["pre"])
    out["asm_post"] = assembly_rates(out["post"])

    # decode the cued pattern (leave-one-out, correlation to class centroids:
    # compares which cells are active, ignoring drifts in overall rate)
    def loo(X, y):
        if min(np.sum(y == p) for p in PATTERNS) < 2:
            return np.nan
        def z(v):
            v = v - v.mean(-1, keepdims=True)
            n = np.linalg.norm(v, axis=-1, keepdims=True)
            return v / np.where(n > 0, n, 1)
        ok = 0
        for i in range(len(y)):
            m = np.ones(len(y), bool); m[i] = False
            cents = z(np.array([X[m & (y == p)].mean(0) for p in PATTERNS]))
            ok += PATTERNS[int(np.argmax(cents @ z(X[i])))] == y[i]
        return ok / len(y)
    out["decode_late"] = loo(post["late"], post["labels"])
    out["decode_cue"] = loo(post["cue"], post["labels"])

    # decoding through time (100 ms bins) after cue offset
    bins = np.arange(-100, C5["delay_ms"] + C5["reset_ms"] + C5["pause_ms"], 100)
    acc_t = []
    for b in bins:
        X = np.array([counts(spk_t, spk_id, n_exc, t + off + b, t + off + b + 100)
                      for t in post["onsets"]], float)
        acc_t.append(loo(X, post["labels"]))
    out["decode_time"] = (bins + 50, np.array(acc_t))

    # recurrent weights within vs between assemblies
    w_in, w_out, w0_in, w0_out = [], [], [], []
    for po, pr, nc in net["ee_ncs"]:
        a, b = member[po], member[pr]
        if a < 0 or b < 0:
            continue
        (w_in if a == b else w_out).append(nc.weight[1])
        (w0_in if a == b else w0_out).append(nc.weight[0])
    out["w_ee"] = dict(within=(np.mean(w0_in) if w0_in else np.nan, np.mean(w_in) if w_in else np.nan),
                       between=(np.mean(w0_out) if w0_out else np.nan, np.mean(w_out) if w_out else np.nan),
                       n_within=len(w_in))

    # learned assembly strength, measured like the probe's `share`: the
    # fraction of blob cells' recurrent input that comes from their own blob
    blob = net["blob"]
    shares = {}
    for k, p in enumerate(PATTERNS):
        own = {"start": 0.0, "end": 0.0}; tot = {"start": 0.0, "end": 0.0}
        for po, pr, nc in net["ee_ncs"]:
            if blob[po] != k:
                continue
            tot["start"] += nc.weight[0]; tot["end"] += nc.weight[1]
            if blob[pr] == k:
                own["start"] += nc.weight[0]; own["end"] += nc.weight[1]
        shares[p] = tuple(own[x] / tot[x] if tot[x] else np.nan for x in ("start", "end"))
    out["blob_share"] = shares
    return out


# ------------------------------------------------------------------- run
def run(n_cells, threads, seed=1, out="stage5_memory.png", verbose=True, live=False):
    t0 = time.perf_counter()
    net = build(n_cells, seed, threads, verbose)
    rng = net["rng"]
    proto, tstop = make_protocol(rng)
    if verbose:
        comp = sum(c.n_compartments() for c in net["cells"])
        print(f"{n_cells:,} cells, {comp:,} compartments, "
              f"{len(net['ee_ncs']):,} plastic recurrent + {len(net['plastic']):,} plastic input "
              f"synapses; {tstop / 1000:.1f} s simulated; built in {time.perf_counter() - t0:.0f} s")
        within = [net["blob"][po] == net["blob"][pr] for po, pr, _ in net["ee_ncs"]
                  if net["blob"][po] >= 0]
        print(f"recurrent inputs per E cell: {net['ee_indegree']:.1f}; blob radius "
              f"{net['blob_radius']:.0f} um; inputs to blob cells from their own blob: "
              f"{np.mean(within):.0%}")

    h.dt = 0.025
    h.finitialize(-65)
    schedule(net, proto, tstop, rng)

    n_exc = net["n_exc"]
    n_inh = n_cells - n_exc
    bar = progress.ProgressBar(tstop, "") if verbose else None
    dash = None
    if live:
        dash = progress.LiveDashboard(PATTERNS, COLORS, f"Stage 5 live: {n_cells:,} neurons")
        dash.ax_resp.set_title("Delay activity after each cue")
        dash.add_weights(0.0, s4.group_weights(net))
    names = {"pre": "pre-test", "train": "training", "post": "post-test"}
    wall = time.perf_counter()
    for i, (ph, stim, t_on, kind) in enumerate(proto):
        set_learning(net, kind == "train")
        end = proto[i + 1][2] if i + 1 < len(proto) else tstop
        n_before = len(net["spk_t"])
        h.continuerun(end)
        if kind == "train":
            if s4.C4["normalize"]:
                s4.normalize(net)
            if C5["ee_normalize"]:
                normalize_ee(net)
        new_t = net["spk_t"].as_numpy()[n_before:]
        new_id = net["spk_id"].as_numpy()[n_before:]
        dur = (end - t_on) / 1000
        rate_e = np.sum(new_id < n_exc) / n_exc / dur
        rate_i = np.sum(new_id >= n_exc) / max(n_inh, 1) / dur
        if bar:
            bar.update(h.t, phase=names[ph],
                       info=f"trial {i + 1}/{len(proto)}  E {rate_e:4.1f} Hz")
        if dash:
            dash.add_activity(h.t / 1000, rate_e, rate_i)
            if kind == "memory":
                a = t_on + C5["cue_ms"] + C5["late"][0]
                b = t_on + C5["cue_ms"] + C5["late"][1]
                m = (new_t >= a) & (new_t < b) & (new_id < n_exc)
                dash.add_response(ph, stim, np.sum(m) / n_exc / ((b - a) / 1000))
            else:
                dash.add_weights(h.t / 1000, s4.group_weights(net))
            dash.draw(names[ph])
    if bar:
        bar.close()
    sim_min = (time.perf_counter() - wall) / 60

    spk_t = net["spk_t"].as_numpy().copy()
    spk_id = net["spk_id"].as_numpy().astype(int)
    res = analyse(net, proto, spk_t, spk_id)
    res["sim_minutes"] = sim_min

    if verbose:
        # print the report and also save it next to the figure
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            print(f"Stage 5 results: {n_cells:,} cells; settings " +
                  ", ".join(f"{k}={C5[k]}" for k in ("nmda_ratio", "nmda_sat", "ie_gain",
                                                      "bg_scale", "bg_noise", "map_sigma",
                                                      "reset_w") if k in C5))
            report(res, n_cells)
        print(buf.getvalue(), end="")
        if out:
            txt = os.path.splitext(out)[0] + ".txt"
            with open(txt, "w") as f:
                f.write(buf.getvalue())
            print(f"Saved {txt}")
    if out:
        plot(net, res, proto, spk_t, spk_id, n_cells, out)
        if verbose:
            print(f"Saved {out}")
    return res


def report(res, n_cells):
    m = res["member"]
    print(f"\nAssemblies (cells strongly selective after training): " +
          ", ".join(f"{p} {np.sum(m == i)}" for i, p in enumerate(PATTERNS)))
    w = res["w_ee"]
    print(f"Recurrent weights (uS): within assemblies {w['within'][0]:.4f} -> {w['within'][1]:.4f}, "
          f"between {w['between'][0]:.4f} -> {w['between'][1]:.4f}")
    g = res["blob_share"]
    need = C5.get("required_share")
    print("Learned assembly strength (share of input from own assembly, start -> end): " +
          ", ".join(f"{p} {g[p][0]:.0%}->{g[p][1]:.0%}" for p in PATTERNS) +
          (f"   probe says {need:.0%} is needed" if need else ""))
    print("\nLate delay (0.6-1.0 s after the cue ended), firing rate in Hz")
    print(f"{'cued':>6}{'':3}{'cued assembly':>15}{'other assemblies':>18}{'baseline':>10}")
    for lab, key in (("before", "asm_pre"), ("after", "asm_post")):
        print(f"  {lab} training")
        for p in PATTERNS:
            r = res[key][p]
            tag = "" if p in TRAINED else "  (untrained)"
            print(f"{p:>6}{'':3}{r['own_late']:15.1f}{r['other_late']:18.1f}{r['base']:10.1f}{tag}")
    print(f"\nDecoding the cued pattern from {n_cells:,}-cell activity (chance 25%):")
    print(f"  during the cue {res['decode_cue']:.0%}, late in the delay (no input) "
          f"{res['decode_late']:.0%}")
    trained = [res["asm_post"][p] for p in TRAINED]
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore", RuntimeWarning)
        gain = np.nanmean([r["own_late"] - r["other_late"] for r in trained])
    d = res["asm_post"]["D"]
    print("\nVerdict:", "MEMORY HELD" if gain > 2 and res["decode_late"] > 0.5 else
          "NO CLEAR MEMORY",
          f"(cued assembly exceeds others by {gain:+.1f} Hz late in the delay; "
          f"untrained D: {d['own_late'] - d['other_late']:+.1f} Hz)")


def plot(net, res, proto, spk_t, spk_id, n_cells, out):
    fig = plt.figure(figsize=(15, 11))
    gs = fig.add_gridspec(3, 4, height_ratios=[1.5, 1.1, 1.1], hspace=0.55, wspace=0.38)
    n_exc, member = net["n_exc"], res["member"]

    # raster of post-test, cells grouped by assembly
    ax = fig.add_subplot(gs[0, :])
    key = np.where(member >= 0, member, len(PATTERNS))
    order = np.argsort(key, kind="stable")
    rank = np.empty(n_exc, int); rank[order] = np.arange(n_exc)
    post = [(s, t) for p, s, t, k in proto if p == "post"]
    t_a = post[0][1] - 100
    t_b = post[-1][1] + C5["cue_ms"] + C5["delay_ms"] + C5["reset_ms"] + C5["pause_ms"]
    m = (spk_t >= t_a) & (spk_t < t_b) & (spk_id < n_exc)
    step = max(1, n_exc // 700)
    m &= rank[np.clip(spk_id, 0, n_exc - 1)] % step == 0
    ax.scatter(spk_t[m] / 1000, rank[spk_id[m]], s=0.6, c="k", lw=0)
    for s, t in post:
        ax.axvspan(t / 1000, (t + C5["cue_ms"]) / 1000, color=COLORS[s], alpha=0.35, lw=0)
        ax.axvspan((t + C5["cue_ms"]) / 1000, (t + C5["cue_ms"] + C5["delay_ms"]) / 1000,
                   color=COLORS[s], alpha=0.07, lw=0)
        r0 = t + C5["cue_ms"] + C5["delay_ms"]
        ax.axvspan(r0 / 1000, (r0 + C5["reset_ms"]) / 1000, color="k", alpha=0.25, lw=0)
    y0 = 0
    for i, p in enumerate(PATTERNS):
        n = int(np.sum(member == i))
        if n >= 0.02 * n_exc:
            ax.axhline(y0 + n, c="gray", lw=0.4)
            ax.text(t_b / 1000 + 0.05, y0 + n / 2, p, color=COLORS[p], va="center",
                    fontweight="bold")
        y0 += n
    ax.set(xlim=(t_a / 1000, t_b / 1000), ylim=(0, n_exc), xlabel="time (s)",
           ylabel="E cells grouped by assembly",
           title="Post-test memory trials: strong shading = cue, faint = delay (no input), "
                 "dark = reset")

    # assembly activity through a trial, cued pattern vs others
    bins = np.arange(-200, C5["cue_ms"] + C5["delay_ms"] + C5["reset_ms"] + C5["pause_ms"], 25)
    for j, ph in enumerate(("pre", "post")):
        ax = fig.add_subplot(gs[1, j * 2:(j + 1) * 2])
        onsets = [(s, t) for p, s, t, k in proto if p == ph and k == "memory"]
        for i, p in enumerate(PATTERNS):
            cells_p = np.where(member == i)[0]
            if not len(cells_p):
                continue
            own, oth = [], []
            for s, t in onsets:
                sel = np.isin(spk_id, cells_p)
                h_, _ = np.histogram(spk_t[sel] - t, np.r_[bins, bins[-1] + 25])
                (own if s == p else oth).append(h_ / len(cells_p) / 0.025)
            ls = "-" if p in TRAINED else ":"
            if own:
                ax.plot(bins / 1000, np.mean(own, 0), c=COLORS[p], lw=1.5, ls=ls,
                        label=f"{p} cued" + ("" if p in TRAINED else " (untrained)"))
            if oth and i == 0:
                ax.plot(bins / 1000, np.mean(oth, 0), c="gray", lw=1, label="A when others cued")
        ax.axvspan(0, C5["cue_ms"] / 1000, color="k", alpha=0.08)
        r0 = (C5["cue_ms"] + C5["delay_ms"]) / 1000
        ax.axvspan(r0, r0 + C5["reset_ms"] / 1000, color="k", alpha=0.2)
        ax.set(xlabel="time from cue onset (s)", ylabel="assembly rate (Hz)",
               title=f"Each assembly's activity when its pattern is cued ({'before' if ph == 'pre' else 'after'} training)")
        ax.legend(fontsize=7, ncol=2)

    ax = fig.add_subplot(gs[2, 0:2])
    x = np.arange(len(PATTERNS))
    for j, key in enumerate(("asm_pre", "asm_post")):
        own = [res[key][p]["own_late"] for p in PATTERNS]
        oth = [res[key][p]["other_late"] for p in PATTERNS]
        ax.bar(x + (j - 0.5) * 0.38, np.array(own) - np.array(oth), 0.36,
               color=["#bbb", "#333"][j], label=["before", "after"][j])
    ax.axhline(0, c="k", lw=0.6)
    ax.set(xticks=x, xticklabels=["A", "B", "C", "D\n(untrained)"],
           ylabel="cued minus other assemblies (Hz)",
           title="Memory held late in the delay (0.6-1.0 s, no input)")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[2, 2])
    tb, acc = res["decode_time"]
    ax.plot(tb / 1000, acc, "o-", c="#333", ms=3)
    ax.axhline(0.25, ls="--", c="k", lw=0.7)
    ax.axvspan(-0.1, 0, color="k", alpha=0.08)
    ax.axvspan(C5["delay_ms"] / 1000, (C5["delay_ms"] + C5["reset_ms"]) / 1000, color="k", alpha=0.2)
    ax.set(ylim=(0, 1.05), xlabel="time after cue ended (s)", ylabel="decoding accuracy",
           title="Which pattern was shown? (after)")

    ax = fig.add_subplot(gs[2, 3])
    w = res["w_ee"]
    ax.bar([0, 1], [w["within"][0], w["between"][0]], 0.36, color="#bbb", label="start")
    ax.bar([0.38, 1.38], [w["within"][1], w["between"][1]], 0.36, color="#333", label="end")
    ax.set(xticks=[0.19, 1.19], xticklabels=["within\nassembly", "between\nassemblies"],
           ylabel="mean E→E weight (uS)", title="Recurrent wiring learned")
    ax.legend(fontsize=8)

    fig.suptitle(f"Stage 5: working memory in {n_cells:,} multi-compartment neurons", y=0.995)
    fig.savefig(out, dpi=110, bbox_inches="tight")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=int, default=2000)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--nmda", type=float, default=None,
                    help="NMDA:AMPA ratio on recurrent synapses (memory strength)")
    ap.add_argument("--out", default="stage5_memory.png")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--params", default=PARAMS_FILE,
                    help="settings file written by probe_memory.py (used if present)")
    a = ap.parse_args()
    load_params(a.params)
    if a.nmda is not None:
        C5["nmda_ratio"] = a.nmda
    run(a.cells, a.threads, a.seed, a.out, live=a.live)
    if a.live:
        plt.close("all")
        plt.figure(figsize=(14, 10)); plt.imshow(plt.imread(a.out)); plt.axis("off")
        print("  Close the results window to exit.")
        plt.show()


if __name__ == "__main__":
    main()
