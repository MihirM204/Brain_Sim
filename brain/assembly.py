"""
Assemble modules into loops or the whole brain.

    from brain.assembly import Brain
    b = Brain(modules=["thalamus", "basal_ganglia"], sides=("L",), loops=["basal-ganglia"])
    b.run(2000)
    b.region("L", "thalamus").pops["motor_relay"].rates(500, 2000)

Build once, place twice: each module's build() makes one copy; Brain
builds a left and a right copy (the brainstem is one midline group) and
joins them with the pathways of connectome.py. Every afferent port that
no included pathway feeds is fed with generated stand-in trains, so any
subset of modules runs as a closed system, and the same assembly code
serves the loop tests and the whole brain.
"""
import importlib

import numpy as np

from brain import connectome
from brain.regions import REGISTRY, base
from brain.regions.base import Region, simulate

CORTEX = ("sensory_cortex", "association_cortex", "prefrontal_cortex", "motor_cortex")
ALL_MODULES = ["brainstem", "cerebellum", "thalamus", "basal_ganglia", "hippocampus"] + list(CORTEX)
MIDLINE = ("brainstem",)

# generated stand-in input for ports that no included pathway feeds:
# port -> (number of trains, rate in Hz); None = nothing
STAND_INS = {
    "thalamus": {"l6_sensory": (150, 8.0), "l6_motor": (150, 8.0), "l6_mediodorsal": (150, 8.0),
                 "l6_reticular": (150, 8.0), "gpi_motor": (60, 40.0), "gpi_mediodorsal": (60, 40.0),
                 "cerebellar_motor": (16, 45.0), "l5_mediodorsal": (120, 20.0)},
    "basal_ganglia": {"cortex": (300, 4.0), "hyperdirect": (300, 4.0)},
    "cerebellum": {"mossy": (200, 25.0)},
    "brainstem": {"motor_cortex": (48, 10.0)},
    "hippocampus": {"entorhinal": (200, 10.0)},
}
for _a in CORTEX:
    STAND_INS[_a] = {"thalamus": (150, 5.0), "feedforward": (150, 5.0), "feedback": (150, 5.0)}

# physiological firing ranges (Hz, population mean) for the health checks
RANGES = {
    "brainstem": {"dopamine": (1, 8), "noradrenaline": (1, 8), "serotonin": (1, 8), "acetylcholine": (1, 8), "pontine": (1, 40)},
    "cerebellum": {"granule": (0.1, 20), "golgi": (2, 40), "purkinje": (20, 120), "deep_nuclear": (5, 80), "olive": (0.2, 5), "basket": (3, 60)},
    "thalamus": {"sensory_relay": (1, 40), "motor_relay": (1, 40), "mediodorsal_relay": (1, 40), "reticular": (2, 50)},
    "basal_ganglia": {"msn_d1": (0.0, 8), "msn_d2": (0.0, 8), "striatal_fs": (0.0, 60), "gpe": (15, 80), "gpi": (20, 100), "stn": (5, 50)},
    "hippocampus": {"dentate": (0.05, 3), "ca3": (0.5, 12), "ca1": (0.5, 15), "basket": (2, 60), "basket_ca1": (2, 60)},
}
for _a in CORTEX:
    RANGES[_a] = {"l23": (0.3, 20), "l4": (0.3, 20), "l5": (0.3, 20), "l6": (0.3, 20), "basket": (1, 60), "martinotti": (0.5, 40)}


class Brain:
    def __init__(self, modules=None, sides=("L", "R"), loops=None, threads=None, seed=None, tstop=5000.0,
                 sensory_rate_fn=None, build_opts=None, stand_in_rate_fns=None, verbose=True, sensory_trains=None,
                 sensory_groups=None):
        """modules: module names to include (default all). loops: names of
        connectome loops to wire (default all whose ends are present).
        sensory_rate_fn(t): rate of the generated sensory trains into the
        sensory thalamus (default 10 Hz). build_opts: {module: {kwargs}}.
        stand_in_rate_fns: {(module, port): rate_fn(t)} replaces the constant
        rate of that stand-in input (the way to inject a pattern into a
        partial assembly); the key may also be (side, module, port).
        sensory_trains: explicit spike trains (list of arrays, ms) for the
        sensory thalamus instead of sensory_rate_fn - the world of a task.
        sensory_groups: lists of train indices, one per patch of the sensory
        map: group g reaches only the g-th third of the sensory relay cells
        (a topographic map, as receptive fields are); without it every relay
        cell samples all trains."""
        self.modules = list(modules or ALL_MODULES)
        self.sides = tuple(sides)
        self.tstop = tstop
        self.seed = base.CONFIG["simulation"]["seed"] if seed is None else seed
        self.threads = threads or base.CONFIG["simulation"]["threads"]
        self.rng = np.random.default_rng(self.seed + 1000)
        self.regions = {}        # (side, module) -> Region
        self.pathways = []       # (Pathway, side, n_synapses)
        self.fed = set()         # (side, module, port) fed by a pathway
        self.verbose = verbose
        # per-module options for the assembled brain (callers' build_opts). The sensory
        # area's sharper columns now live in cortex.AREA_OPTS, so its region test sees them too
        opts = {}
        for m_, kw_ in (build_opts or {}).items():
            opts.setdefault(m_, {}).update(kw_)
        sensory_rate_fn = sensory_rate_fn or (lambda t: 10.0)

        # build
        k = 0
        for m in self.modules:
            mod = importlib.import_module(REGISTRY[m])
            for side in (("M",) if m in MIDLINE else self.sides):
                kw = dict(threads=self.threads, seed=self.seed + 17 * k, tstop=tstop, generated=False)
                k += 1
                if m in CORTEX:
                    kw["name"] = m
                if m == "thalamus":
                    kw["sensory_rate_fn"] = None if sensory_trains is not None else sensory_rate_fn
                kw.update(opts.get(m, {}))
                r = mod.build(**kw)
                if m == "thalamus" and sensory_trains is not None:
                    srcs = [r.spike_source(np.asarray(t, dtype=float)) for t in sensory_trains]
                    if sensory_groups is None:
                        r.feed("sensory", srcs)
                    else:
                        spec = r.ports["sensory"][0]
                        pop = spec["post"]
                        patches = np.array_split(np.arange(pop.n), len(sensory_groups))
                        for g, idxs in enumerate(sensory_groups):
                            r.drive(pop, [srcs[i] for i in idxs], w=spec["w"], k=spec["k"], delay=spec["delay"],
                                    post_idx=patches[g], label=f"sensory patch {g}->sensory_relay")
                r.name, r.side, r.module = f"{side}.{m}", side, m
                self.regions[(side, m)] = r
        # wire
        want = set(connectome.LOOPS) if loops is None else set(loops)   # [] = no pathways at all
        live = []
        from brain.regions import basal_ganglia as _bgm
        for p in connectome.PATHWAYS:
            if p.loop not in want:
                continue
            if _bgm.PARALLEL_LOOPS and connectome.motor_loop_excluded(p):
                continue
            for side in self.sides:
                src = self.region(side, p.src_region)
                dst = self.region(self._other(side) if p.cross else side, p.dst_region)
                if src is not None and dst is not None:
                    live.append((p, side, src, dst))
        # shared-fan-in targets split their k between the pathways that reach the
        # same cells: key = (port, target population, which of its cells)
        def share_keys(p, side, dst):
            sel = self._selector(dst, p.post, side)
            keys = {}
            for j, s in enumerate(getattr(dst, "ports", {}).get(p.dst_port, [])):
                if s.get("shared"):
                    idx = sel(s["post"]) if sel is not None else None
                    keys[j] = (dst.name, p.dst_port, j, None if idx is None else tuple(np.asarray(idx).tolist()))
            return keys
        # (each pathway's part is proportional to its `share`, equal by default)
        n_into = {}
        for p, side, src, dst in live:
            for key in share_keys(p, side, dst).values():
                n_into[key] = n_into.get(key, 0.0) + p.share
        seen = {}
        for p, side, src, dst in live:
            share = {}
            for j, key in share_keys(p, side, dst).items():
                c = seen.get(key, 0.0)
                seen[key] = c + p.share
                share[j] = (c, p.share, n_into[key])
            n = dst.wire(p.dst_port, src.pops[p.src_pop], scale=p.scale, delay=p.delay, k=p.k,
                         share=share,
                         pre_idx=self._select(src, p.src_pop, p.pre, side),
                         post_idx=self._selector(dst, p.post, side),
                         label=f"{src.name}.{p.src_pop}->{dst.name}:{p.dst_port}")
            self.pathways.append((p, side, n))
            self.fed.add((dst.side, dst.module, p.dst_port))
        # stand-ins for everything left unfed
        self.stand_ins = []
        for (side, m), r in self.regions.items():
            for port, spec in STAND_INS.get(m, {}).items():
                if (side, m, port) in self.fed or port not in getattr(r, "ports", {}):
                    continue
                n, rate = spec
                fns = stand_in_rate_fns or {}
                fn = fns.get((side, m, port), fns.get((m, port)))
                if fn is not None:
                    srcs = [r.spike_source(Region.modulated_times(self.rng, fn, 0, tstop)) for _ in range(n)]
                else:
                    srcs = [r.spike_source(Region.poisson_times(self.rng, rate, 0, tstop)) for _ in range(n)]
                r.feed(port, srcs)
                self.stand_ins.append((r.name, port, n, rate if fn is None else "pattern"))
        self._wire_neuromodulators()

    # ---------------------------------------------------------------- helpers
    def _other(self, side):
        return self.sides[(self.sides.index(side) + 1) % len(self.sides)]

    def region(self, side, module):
        if module in MIDLINE:
            return self.regions.get(("M", module))
        return self.regions.get((side, module))

    def _half(self, pop, side):
        halves = np.array_split(np.arange(pop.n), max(len(self.sides), 2))
        return halves[self.sides.index(side)]

    def _select(self, r, pop_name, sel, side):
        if sel is None:
            return None
        pop = r.pops[pop_name]
        if sel == "half":
            return self._half(pop, side)
        if sel[0] in "ht" and sel[1:].isdigit():
            return np.array_split(np.arange(pop.n), 2 if sel[0] == "h" else 3)[int(sel[1:])]
        if sel.startswith("ch"):
            return r.channels[int(sel[2:])][pop_name]
        raise ValueError(sel)

    def _selector(self, r, sel, side):
        """post selector: a function of the target population (ports can hold
        several populations), or None."""
        if sel is None:
            return None
        if sel == "half":
            return lambda pop: self._half(pop, side)
        if sel[0] in "ht" and sel[1:].isdigit():
            return lambda pop: np.array_split(np.arange(pop.n), 2 if sel[0] == "h" else 3)[int(sel[1:])]
        if sel.startswith("ch"):
            ch = int(sel[2:])
            return lambda pop: r.channels[ch][pop.name] if pop.name in r.channels[ch] else None
        raise ValueError(sel)

    def _wire_neuromodulators(self):
        """Brainstem levels -> knobs in the target regions (connectome.EFFECTS)."""
        bs = self.region("M", "brainstem")
        self.modulators = {}
        if bs is None:
            return
        self.modulators = bs.mods
        for name, targets in connectome.EFFECTS.items():
            for module, knob in targets:
                for side in self.sides:
                    r = self.region(side, module)
                    if r is not None and hasattr(r, knob):
                        bs.mods[name].add_effect(_throttled(getattr(r, knob)))
        # arousal of the thalamus: mean of noradrenaline and acetylcholine
        thal = [self.region(s, "thalamus") for s in self.sides]
        thal = [t for t in thal if t is not None]
        if thal:
            def arousal(_level):
                a = np.mean([bs.mods[n].level for n in connectome.AROUSAL_SOURCES])
                for t in thal:
                    t.set_arousal(a)
            fn = _throttled(arousal)
            for n in connectome.AROUSAL_SOURCES:
                bs.mods[n].add_effect(fn)

    # ---------------------------------------------------------------- running
    def run(self, tstop=None, chunk=10.0, show=True, callbacks=(), t_start=None):
        tstop = tstop or self.tstop
        regs = list(self.regions.values())
        self.wall = simulate(regs, tstop, chunk=chunk, show=show, threads=self.threads,
                             name="brain" if len(self.modules) > 2 else "+".join(self.modules),
                             callbacks=callbacks, t_start=t_start)
        return self.wall

    # ---------------------------------------------------------------- checks
    def n_cells(self):
        return sum(r.n_cells() for r in self.regions.values())

    def n_compartments(self):
        return sum(r.n_compartments() for r in self.regions.values())

    def describe(self):
        lines = [f"{self.n_cells()} cells, {self.n_compartments()} compartments, "
                 f"{len(self.regions)} regions, {len(self.pathways)} pathways wired"]
        for p, side, n in self.pathways:
            lines.append(f"  {side} {p.src_region}.{p.src_pop} -> {'other side ' if p.cross else ''}{p.dst_region}:{p.dst_port}  {n} synapses")
        for name, port, n, rate in self.stand_ins:
            lines.append(f"  stand-in {name}:{port}  {n} trains at {rate:g} Hz")
        return "\n".join(lines)

    def health(self, t0, t1):
        """Every population of every region: mean rate, max rate, fraction
        silent, ISI CV, and whether the mean is inside its physiological
        range (RANGES) with no runaway cell (> 3x the upper bound)."""
        out = {}
        for (side, m), r in self.regions.items():
            for name, p in r.pops.items():
                rates = p.rates(t0, t1)
                cv = p.cvs(t0, t1)
                lo, hi = RANGES.get(m, {}).get(name, (0.0, 1e9))
                mean = float(rates.mean())
                out[f"{r.name}.{name}"] = dict(mean=mean, max=float(rates.max()), silent=float(np.mean(rates == 0)),
                                               cv=float(np.median(cv)) if len(cv) else np.nan,
                                               lo=lo, hi=hi, ok=bool(lo <= mean <= hi and rates.max() <= 3 * hi))
        return out

    def health_lines(self, t0, t1):
        """(all_ok, lines) for a report."""
        h = self.health(t0, t1)
        lines = [f"        {'OK ' if v['ok'] else 'OUT'} {k:<36} {v['mean']:6.1f} Hz (max {v['max']:5.0f}, CV {v['cv']:.2f}, silent {100 * v['silent']:3.0f}%)  range {v['lo']:g}-{v['hi']:g}"
                 for k, v in h.items()]
        return all(v["ok"] for v in h.values()), lines


def _throttled(fn, eps=0.02):
    """Apply fn(level) only when the level has moved by more than eps."""
    last = [None]

    def wrapped(level):
        if last[0] is None or abs(level - last[0]) > eps:
            last[0] = level
            fn(level)
    return wrapped
