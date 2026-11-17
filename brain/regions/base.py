"""
Region framework: populations of library cells, wiring, generated input,
recording, health checks and figures. Every region module builds on this.

    r = Region("brainstem", seed=1)
    da = r.pop("dopamine", modulator.Cell, 24)
    r.connect(src, dst, p=0.1, w=0.001, kind="E")
    r.poisson(dst, rate=5.0, w=0.0005)
    r.run(2000)
    r.rates(da, 500, 2000)
"""
import json
import os
import time

import numpy as np
from neuron import h

from brain.cells import base as cellbase  # noqa: F401  (loads stdrun, sets celsius)

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = json.load(open(os.path.join(os.path.dirname(HERE), "config.json")))
# BRAIN_SCALE overrides config.json's scale for this process (develop at 1.0,
# confirm at 4.363 = 50k cells): `BRAIN_SCALE=1 python brain/run_task.py ...`
if os.environ.get("BRAIN_SCALE"):
    CONFIG["scale"] = float(os.environ["BRAIN_SCALE"])
# BRAIN_DT overrides the time step (ms) for this process (config.json keeps 0.025, which the tests use): dt 0.05 passed
# all cell, region and loop tests on 17 Nov 2026 (worktree brain-sim-dt05) and is used for probes and S-D
if os.environ.get("BRAIN_DT"):
    CONFIG["simulation"]["dt"] = float(os.environ["BRAIN_DT"])

SYN = {   # (tau_rise, tau_decay, reversal) for each transmitter effect
    "E": (0.5, 3.0, 0.0),        # AMPA-like
    "E_slow": (2.0, 100.0, 0.0),  # NMDA-like, no Mg block (use AmpaNmdaSTDP for the real thing)
    "I": (1.0, 8.0, -75.0),      # GABA-A
    "I_slow": (10.0, 100.0, -90.0),  # GABA-B-like
}


class Population:
    def __init__(self, region, name, cell_cls, n, gid0, box, cell_kwargs=None):
        self.region, self.name, self.cell_cls, self.n = region, name, cell_cls, n
        kw = cell_kwargs or {}
        self.cells = []
        for i in range(n):
            c = cell_cls(**kw) if kw else cell_cls()
            c.gid = gid0 + i
            self.cells.append(c)
        self.gids = np.arange(gid0, gid0 + n)
        self.kind = cell_cls.kind
        rng = region.rng
        self.pos = rng.random((n, 3)) * np.array(box, dtype=float)
        for c, (x, y, z) in zip(self.cells, self.pos):
            c.set_position(x, y, z)
        # spike recording
        self.spk_t, self.spk_id = h.Vector(), h.Vector()
        for c in self.cells:
            det = c.spike_detector()
            det.record(self.spk_t, self.spk_id, c.gid)
        self.v_rec = {}

    def __len__(self):
        return self.n

    def record_v(self, i=0, seg=None):
        seg = seg or self.cells[i].soma(0.5)
        self.v_rec[i] = h.Vector().record(seg._ref_v)
        return self.v_rec[i]

    def spikes(self, t0=0.0, t1=None):
        """Spike times and local cell indices in [t0, t1)."""
        t = np.array(self.spk_t)
        ids = np.array(self.spk_id).astype(int) - self.gids[0]
        t1 = np.inf if t1 is None else t1
        m = (t >= t0) & (t < t1)
        return t[m], ids[m]

    def rates(self, t0, t1):
        _, ids = self.spikes(t0, t1)
        counts = np.bincount(ids, minlength=self.n)
        return counts / ((t1 - t0) / 1000.0)

    def cvs(self, t0, t1):
        t, ids = self.spikes(t0, t1)
        out = []
        for i in range(self.n):
            s = np.sort(t[ids == i])
            if len(s) >= 4:
                isi = np.diff(s)
                out.append(isi.std() / isi.mean())
        return np.array(out)

    def rate_trace(self, t0, t1, bin_ms=10.0):
        """Population rate (Hz per cell) in bins."""
        t, _ = self.spikes(t0, t1)
        edges = np.arange(t0, t1 + bin_ms, bin_ms)
        counts, _ = np.histogram(t, edges)
        return edges[:-1], counts / self.n / (bin_ms / 1000.0)


class Region:
    def __init__(self, name, seed=None, threads=None, box=(300.0, 300.0, 300.0)):
        self.name = name
        sim = CONFIG["simulation"]
        self.seed = sim["seed"] if seed is None else seed
        self.rng = np.random.default_rng(self.seed)
        self.threads = sim["threads"] if threads is None else threads
        self.box = box
        self.pops = {}
        self.keep = []           # NEURON objects that must stay alive
        self.n_syn = {}
        self.ncs = {}            # label -> NetCons, so pathways can be scaled during a run
        self.nc_meta = {}        # label -> (pre_pop, pre_index, post_pop, post_index) per NetCon (connect only)
        self.inputs = {}
        self.callbacks = []      # called every chunk during run(t)
        self._next_gid = 0
        self.pc = h.ParallelContext()
        self.t_rec = None

    # ---------------------------------------------------------- building
    def pop(self, name, cell_cls, n, box=None, **cell_kwargs):
        n = int(round(n * CONFIG.get("scale", 1.0)))
        p = Population(self, name, cell_cls, n, self._next_gid, box or self.box, cell_kwargs)
        self._next_gid += n
        self.pops[name] = p
        return p

    def count(self, module, key):
        return CONFIG[module][key]

    def _targets(self, cell, target):
        if callable(target):
            return target(cell)
        if target == "exc":
            return cell.exc_targets()
        if target == "inh":
            return cell.inh_targets()
        return getattr(cell, f"{target}_targets")()

    def connect(self, pre, post, p=None, k=None, w=0.001, delay=1.0, kind=None,
                target=None, w_cv=0.3, sigma=None, syn=None, label=None, erev=None,
                pre_idx=None, post_idx=None):
        """Wire pre -> post. Either p (connection probability, optionally
        falling off with distance sigma in um) or k (inputs per post cell).
        kind "E"/"I"/"E_slow"/"I_slow" picks the synapse (default from the
        pre cell's kind); target picks where on the post cell ("exc",
        "inh", "apical", "basal" or a callable). delay is a number or
        (min, max) in ms. syn: optional factory seg -> point process."""
        kind = kind or pre.kind
        target = target or ("exc" if kind.startswith("E") else "inh")
        tau1, tau2, e0 = SYN[kind]
        erev = e0 if erev is None else erev
        rng = self.rng
        count = 0
        label = label or f"{pre.name}->{post.name}"
        pre_pool = np.arange(pre.n) if pre_idx is None else np.asarray(pre_idx)
        post_pool = range(post.n) if post_idx is None else post_idx
        for j in post_pool:
            cell = post.cells[j]
            if k is not None:
                cand = pre_pool
                if pre is post:
                    cand = cand[cand != j]
                chosen = rng.choice(cand, size=min(k, len(cand)), replace=False)
            else:
                d = np.linalg.norm(pre.pos[pre_pool] - post.pos[j], axis=1)
                prob = p * (np.exp(-d ** 2 / (2 * sigma ** 2)) if sigma else 1.0)
                if pre is post:
                    prob[pre_pool == j] = 0.0
                chosen = pre_pool[rng.random(len(pre_pool)) < prob]
            if not len(chosen):
                continue
            segs = self._targets(cell, target)
            syns = []
            for seg in segs:
                if syn is not None:
                    s = syn(seg)
                else:
                    s = h.Exp2Syn(seg)
                    s.tau1, s.tau2, s.e = tau1, tau2, erev
                syns.append(s)
            cell.attach(*syns)
            for i in chosen:
                s = syns[rng.integers(len(syns))]
                src = pre.cells[i]
                nc = h.NetCon(src.soma(0.5)._ref_v, s, sec=src.soma)
                nc.threshold = -20
                nc.weight[0] = w * rng.lognormal(0, w_cv) if w_cv else w
                nc.delay = rng.uniform(*delay) if isinstance(delay, (tuple, list)) else delay
                cell.attach(nc)
                self.ncs.setdefault(label, []).append(nc)
                self.nc_meta.setdefault(label, []).append((pre, int(i), post, j))
                count += 1
        self.n_syn[label] = self.n_syn.get(label, 0) + count
        return count

    def poisson(self, post, rate, w, kind="E", target=None, n_per_cell=1,
                start=0.0, stop=1e9, label="background"):
        """Independent Poisson input to every cell of post. Returns the
        NetStims, so the rate can be changed during a run."""
        tau1, tau2, erev = SYN[kind]
        target = target or ("exc" if kind.startswith("E") else "inh")
        stims = []
        for cell in post.cells:
            segs = self._targets(cell, target)
            for m in range(n_per_cell):
                stim = h.NetStim()
                stim.interval = 1000.0 / max(rate, 1e-6)
                stim.number, stim.start, stim.noise = 1e9 if rate > 0 else 0, start, 1
                stim.noiseFromRandom123(cell.gid, self.seed, 1000 + len(stims))
                seg = segs[self.rng.integers(len(segs))]
                s = h.Exp2Syn(seg)
                s.tau1, s.tau2, s.e = tau1, tau2, erev
                nc = h.NetCon(stim, s)
                nc.weight[0], nc.delay = w, 0.1
                cell.attach(stim, s, nc)
                stims.append(stim)
                self.ncs.setdefault(label, []).append(nc)
        self.inputs.setdefault(label, []).extend(stims)
        return stims

    def spike_source(self, times):
        """A generated spike train: its events are queued at the start of
        the run (NetCon.event), so no special mechanism is needed."""
        src = np.sort(np.asarray(times, dtype=float))
        self._sources = getattr(self, "_sources", [])
        self._sources.append(src)
        return len(self._sources) - 1

    def drive(self, post, sources, w, kind="E", target=None, k=1, delay=1.0, label="drive",
              post_idx=None, syn=None):
        """Connect generated spike trains (ids from spike_source) to post:
        each post cell (or each of post_idx) gets k of them at random."""
        tau1, tau2, erev = SYN[kind]
        target = target or ("exc" if kind.startswith("E") else "inh")
        self._queued = getattr(self, "_queued", [])
        count = 0
        for j in (range(post.n) if post_idx is None else post_idx):
            cell = post.cells[j]
            segs = self._targets(cell, target)
            chosen = self.rng.choice(len(sources), size=min(k, len(sources)), replace=False)
            for i in chosen:
                seg = segs[self.rng.integers(len(segs))]
                if syn is not None:
                    s = syn(seg)
                else:
                    s = h.Exp2Syn(seg)
                    s.tau1, s.tau2, s.e = tau1, tau2, erev
                nc = h.NetCon(None, s)
                nc.weight[0], nc.delay = w, 0.1
                cell.attach(s, nc)
                self._queued.append((nc, self._sources[sources[i]] + delay - 0.1))
                self.ncs.setdefault(label, []).append(nc)
                count += 1
        self.n_syn[label] = self.n_syn.get(label, 0) + count
        return count

    # ---------------------------------------------------------- ports
    # A port is a named afferent pathway of a region: the synapses it would
    # receive from another region. Run alone, a port is fed with generated
    # spike trains (feed); in the whole brain, it is wired to the real
    # source population (wire) at the same per-synapse strength, so each
    # region is calibrated once.
    def port(self, name, post, w, k=1, delay=1.0, kind="E", target=None, post_idx=None, label=None, shared=False,
             syn=None):
        """shared=True: k is the cell's total fan-in from this port however many
        pathways reach that cell (wire() splits it between them), so its drive
        stays at calibration whether one cortical area is wired or several."""
        self.ports = getattr(self, "ports", {})
        self.ports.setdefault(name, []).append(dict(post=post, w=w, k=k, delay=delay, kind=kind,
                                                   target=target, post_idx=post_idx, shared=shared, syn=syn,
                                                   label=label or f"{name}->{post.name}"))

    def feed(self, name, sources):
        """Feed port `name` with generated spike trains (ids from spike_source)."""
        for s in getattr(self, "ports", {}).get(name, []):
            self.drive(s["post"], sources, w=s["w"], kind=s["kind"], target=s["target"], k=s["k"],
                       delay=s["delay"], label=s["label"], post_idx=s["post_idx"], syn=s.get("syn"))

    def wire(self, name, pre, scale=1.0, delay=None, pre_idx=None, post_idx=None, label=None, k=None, share=None):
        """Wire port `name` to a real source population (possibly of another
        region). delay overrides the port's (number or (min, max)); pre_idx /
        post_idx restrict the cells on either side; k overrides the fan-in,
        except for shared targets: there share[j] = (c, part, total) says this
        pathway's part of the cells of the port's j-th target runs from c to
        c + part out of total, and it gets that fraction of the target's k
        (no share: the whole k)."""
        n = 0
        for j, s in enumerate(getattr(self, "ports", {}).get(name, [])):
            pidx = post_idx(s["post"]) if callable(post_idx) else post_idx
            if s.get("shared"):
                c, part, total = (share or {}).get(j, (0.0, 1.0, 1.0))
                kk = int(np.floor(s["k"] * (c + part) / total + 1e-9)) - int(np.floor(s["k"] * c / total + 1e-9))   # parts sum to k
                if kk == 0:
                    continue
            else:
                kk = s["k"] if k is None else k
            n += self.connect(pre, s["post"], k=kk, w=s["w"] * scale,
                              delay=s["delay"] if delay is None else delay, kind=s["kind"],
                              target=s["target"], post_idx=s["post_idx"] if pidx is None else pidx,
                              pre_idx=pre_idx, syn=s.get("syn"),
                              label=label or f"{pre.region.name}.{pre.name}->{self.name}.{s['post'].name}")
        return n

    def scale_pathway(self, label, factor):
        """Multiply the current weights of every NetCon under `label` by factor
        (relative to the weights at build time)."""
        base = self._w0 = getattr(self, "_w0", {})
        for nc in self.ncs.get(label, []):
            key = id(nc)
            if key not in base:
                base[key] = nc.weight[0]
            nc.weight[0] = base[key] * factor

    def _queue_events(self):
        for nc, times in getattr(self, "_queued", []):
            for t in times:
                if t > h.t:
                    nc.event(float(t))

    @staticmethod
    def poisson_times(rng, rate_hz, t0, t1):
        n = rng.poisson(rate_hz * (t1 - t0) / 1000.0)
        return np.sort(rng.uniform(t0, t1, n))

    @staticmethod
    def modulated_times(rng, rate_fn, t0, t1, bin_ms=5.0):
        """Poisson spikes whose rate follows rate_fn(t) (Hz)."""
        out = []
        for a in np.arange(t0, t1, bin_ms):
            n = rng.poisson(rate_fn(a) * bin_ms / 1000.0)
            out.extend(rng.uniform(a, a + bin_ms, n))
        return np.sort(out)

    # ---------------------------------------------------------- running
    def run(self, tstop, dt=None, chunk=10.0, v_init=-65.0, show=True):
        self.wall = simulate([self], tstop, dt=dt, chunk=chunk, v_init=v_init, show=show,
                             threads=self.threads, name=self.name)
        return self.wall

    # ---------------------------------------------------------- checks
    def n_cells(self):
        return sum(p.n for p in self.pops.values())

    def n_compartments(self):
        return sum(c.n_compartments() for p in self.pops.values() for c in p.cells)

    def health(self, pop, t0, t1, lo, hi, cv_max=None):
        """Mean rate within [lo, hi] Hz, no cell above 3x hi (runaway),
        and (optionally) irregular timing."""
        r = pop.rates(t0, t1)
        cv = pop.cvs(t0, t1)
        mean = r.mean()
        ok = lo <= mean <= hi and r.max() <= 3 * max(hi, 1)
        if cv_max is not None and len(cv):
            ok = ok and np.median(cv) <= cv_max
        return ok, dict(mean=mean, max=r.max(), silent=np.mean(r == 0), cv=np.median(cv) if len(cv) else np.nan)

    def describe(self):
        pops = ", ".join(f"{p.name} {p.n}x{p.cell_cls.name}" for p in self.pops.values())
        return f"{self.name}: {self.n_cells()} cells, {self.n_compartments()} compartments; {pops}; synapses {self.n_syn}"


def simulate(regions, tstop, dt=None, chunk=10.0, v_init=-65.0, show=True, threads=None, name="brain",
             callbacks=(), t_start=None):
    """Run any number of regions (and the connections between them) together.
    Every region's callbacks are called after each chunk, then `callbacks`.
    t_start: continue from the current h.t instead of initialising."""
    dt = dt or CONFIG["simulation"]["dt"]
    threads = threads or CONFIG["simulation"]["threads"]
    pc = regions[0].pc
    pc.nthread(threads)
    h.dt = dt
    t0 = time.time()
    if t_start is None:
        for r in regions:
            r.t_rec = h.Vector().record(h._ref_t)
        h.finitialize(v_init)
        for r in regions:
            r._queue_events()
        t_begin = 0.0
    else:
        t_begin = h.t
    n_chunks = int(np.ceil((tstop - t_begin) / chunk))
    try:                                   # live activity feed for the viewer (brain/live.py); never stops a run
        from brain import live
        feed = live.attach(regions, name, tstop)
    except Exception:
        feed = None
    bar = None
    if show:
        try:
            import progress
            bar = progress.ProgressBar(n_chunks, name)
        except Exception:
            bar = None
    for i in range(n_chunks):
        h.continuerun(min(t_begin + (i + 1) * chunk, tstop))
        for r in regions:
            for cb in r.callbacks:
                cb(h.t)
        for cb in callbacks:
            cb(h.t)
        if feed:
            feed(h.t)
        if bar and i % 10 == 0:
            bar.update(i, info=f"t = {h.t:.0f} ms")
    if feed:
        feed.close()
    if bar:
        bar.close(f"{tstop:.0f} ms in {time.time() - t0:.0f} s")
    return time.time() - t0
