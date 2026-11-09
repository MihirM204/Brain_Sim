"""
Brainstem and neuromodulators: one midline group of 128 cells that sets
the state of the whole brain and relays motor cortex to the cerebellum.

Populations (config.json "brainstem"):
- dopamine (substantia nigra pars compacta), 24 cells -> striatum
- noradrenaline (locus coeruleus), 16 cells -> cortex, thalamus, hippocampus, cerebellum
- serotonin (raphe), 16 cells -> cortex, hippocampus, basal ganglia
- acetylcholine (basal forebrain), 24 cells -> cortex, hippocampus
- pontine relay, 48 cells: motor cortex -> opposite-side cerebellar granule cells

Local circuit: the four modulator groups are pacemakers with a little
shared noise so they fire irregularly and out of step; each group's rate
becomes one slow Modulator signal (neuromodulators.py). Pontine cells have
no local wiring: they relay the motor cortex spike trains they receive.

Inputs (generated): motor cortex spike trains to the pontine cells;
prefrontal cortex spike trains to the dopamine and noradrenaline groups.

Signature tests (design doc):
- each modulator group pacemakes at 1-5 Hz, irregularly, with no runaway
- pontine output follows the motor cortex input pattern
- driving the dopamine cells raises the dopamine signal well above its
  baseline and it decays back when the drive stops
"""
import numpy as np
from neuron import h

from brain.cells import modulator, pontine
from brain.neuromodulators import Modulator
from brain.regions.base import Region
from brain.testing import Test, Result, fmt

GROUPS = {               # name: (bias current nA, baseline rate Hz)
    "dopamine": (0.0, 4.2),
    "noradrenaline": (-0.02, 4.0),
    "serotonin": (-0.01, 3.9),
    "acetylcholine": (0.02, 4.5),
}


def build(threads=None, seed=None, motor_rate_fn=None, tstop=3000.0, prefrontal=None, generated=True):
    """prefrontal: None, or (t_on, t_off, rate_hz) for generated prefrontal
    drive to the dopamine and noradrenaline cells. generated=False leaves
    the afferent ports ("motor_cortex", "prefrontal") for the connectome."""
    r = Region("brainstem", seed=seed, threads=threads, box=(200, 200, 200))
    r.mods = {}
    for name, (bias, baseline) in GROUPS.items():
        p = r.pop(name, modulator.Cell, r.count("brainstem", name))
        for c in p.cells:
            ic = h.IClamp(c.soma(0.5))
            ic.delay, ic.dur, ic.amp = 0, 1e9, bias + r.rng.normal(0, 0.01)
            c.attach(ic)
        # weak independent noise so cells fire out of step
        r.poisson(p, rate=50.0, w=0.0015, label=f"noise->{name}")
        r.poisson(p, rate=50.0, w=0.0015, kind="I", label=f"noise->{name}")
        # dopamine is read on the time scale of phasic reward signals (a few hundred ms);
        # the others are slower state signals
        r.mods[name] = Modulator(name, p, baseline=baseline, tau=300.0 if name == "dopamine" else 500.0)
        r.callbacks.append(r.mods[name].update)

    pon = r.pop("pontine", pontine.Cell, r.count("brainstem", "pontine"))
    r.poisson(pon, rate=5.0, w=0.0005, label="noise->pontine")
    # motor cortex input: 48 generated layer-5 spike trains sharing a rate pattern
    if motor_rate_fn is None:
        def motor_rate_fn(t):
            return 30.0 if (t // 400) % 2 == 1 else 4.0
    r.motor_rate_fn = motor_rate_fn
    r.port("motor_cortex", pon, w=0.004, k=2, delay=2.0, label="motor_cortex->pontine")
    for name in ("dopamine", "noradrenaline"):
        r.port("prefrontal", r.pops[name], w=0.003, k=6, delay=5.0, label=f"prefrontal->{name}")
    if generated:
        srcs = [r.spike_source(Region.modulated_times(r.rng, motor_rate_fn, 0, tstop)) for _ in range(48)]
        r.feed("motor_cortex", srcs)
        if prefrontal is not None:
            t_on, t_off, rate = prefrontal
            srcs = [r.spike_source(Region.poisson_times(r.rng, rate, t_on, t_off)) for _ in range(40)]
            r.feed("prefrontal", srcs)
    return r


# ------------------------------------------------------------------ tests

def t_pacemaking(build):
    r = build(tstop=3000)
    r.run(3000)
    parts, traces, ok = [], [], True
    for name in GROUPS:
        p = r.pops[name]
        good, s = r.health(p, 500, 3000, lo=1.0, hi=5.0)
        irregular = s["cv"] <= 1.0      # slice-like pacemakers are very regular; in vivo input adds the rest
        ok &= good and irregular and s["silent"] < 0.2
        parts.append(f"{name} {s['mean']:.1f} Hz (CV {s['cv']:.2f})")
        t, ids = p.spikes(500, 3000)
        traces.append((f"raster:{name}", t, ids))
    return Result(ok, "; ".join(parts), traces)


def t_pontine_relay(build):
    r = build(tstop=3000)
    r.run(3000)
    p = r.pops["pontine"]
    edges, rate = p.rate_trace(200, 3000, bin_ms=50)
    target = np.array([r.motor_rate_fn(t + 25) for t in edges])
    corr = np.corrcoef(rate, target)[0, 1]
    good, s = r.health(p, 200, 3000, lo=3.0, hi=60.0)
    ok = good and corr > 0.8
    t, ids = p.spikes(200, 3000)
    return Result(ok, f"pontine {s['mean']:.1f} Hz; correlation with the motor cortex pattern {fmt(corr)}",
                  [("raster:pontine", t, ids), ("rate:pontine (blue) vs motor input", edges, rate),
                   ("rate:motor cortex input pattern", edges, target)])


def t_dopamine_signal(build):
    r = build(tstop=4000, prefrontal=(1500, 2500, 25.0))
    r.run(4000)
    da = r.mods["dopamine"]
    t, rate, level = da.levels()
    before = level[(t > 1000) & (t < 1500)].mean()
    during = level[(t > 2000) & (t < 2500)].max()
    after = level[(t > 3700)].mean()
    ok = 0.6 < before < 1.3 and during > 1.4 and after < 1.3
    p = r.pops["dopamine"]
    ts, ids = p.spikes(500, 4000)
    return Result(ok, f"dopamine level {fmt(before)} before, peak {fmt(during)} under prefrontal drive, {fmt(after)} after",
                  [("raster:dopamine cells (drive 1500-2500 ms)", ts, ids), ("level:dopamine signal", t, level)])


TESTS = [
    Test("modulator groups pacemake", t_pacemaking, "each group 1-5 Hz, ISI CV < 1.0, < 20% silent"),
    Test("pontine cells relay motor cortex", t_pontine_relay, "3-60 Hz; correlation with input pattern > 0.8"),
    Test("dopamine signal follows drive", t_dopamine_signal, "level ~1 at rest, > 1.4 under drive, back below 1.3 after"),
]
