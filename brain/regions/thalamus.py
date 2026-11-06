"""
Thalamus: one hemisphere's relay nuclei and reticular nucleus, 480 cells
(config.json "thalamus").

Populations and circuit:
- three relay nuclei of 120 cells: sensory (-> sensory cortex L4), motor
  (-> motor cortex; input from basal ganglia and cerebellum) and
  mediodorsal (<-> prefrontal cortex)
- reticular nucleus, 120 cells: a GABAergic sheet that every relay axon
  and every cortical feedback axon passes through and excites, and that
  inhibits the relay cells (GABA-A plus a slower GABA-B-like component)
- reticular cells inhibit each other weakly
- cortical layer 6 feedback (generated here) excites relay and reticular
  cells; sensory input (generated) excites the sensory relay

Signature tests (design doc):
- relay mode: under awake-like drive (cortical feedback + sensory input)
  relay cells fire single spikes that follow the sensory input pattern
- spindles: with the drive withdrawn, a brief reticular volley sets the
  relay-reticular loop oscillating at 7-14 Hz (relay rebound bursts
  excite the reticular cells, whose inhibition primes the next rebound)
"""
import numpy as np
from neuron import h

from brain.cells import relay, reticular
from brain.regions.base import Region
from brain.testing import Test, Result, fmt

NUCLEI = ("sensory", "motor", "mediodorsal")
RE_AROUSAL_BIAS = 0.02
INH_AROUSAL = 0.5
INH_B_AROUSAL = 0.85         # the slow (GABA-B) inhibition is almost shut off when awake
RELAY_AROUSAL_BIAS = 0.055
RELAY_NOISE_RATE, RELAY_NOISE_W = 40.0, 0.0025   # background input to relay cells; scaled by NOISE_FLOOR + (1 - NOISE_FLOOR) * arousal
NOISE_FLOOR = 0.1
GPI_W, GPI_K = 0.0006, 6     # basal-ganglia output onto motor / mediodorsal relay cells (calibrated in the loop test)


def build(threads=None, seed=None, tstop=3000.0, cortex_rate=8.0, sensory_rate_fn=None,
          re_kick=None, arousal=1.0, generated=True):
    """arousal: 0-1, the depolarising action of acetylcholine and noradrenaline on
    relay cells (RELAY_AROUSAL_BIAS nA at 1), which moves them from burst to tonic mode,
    and the depolarised, tonic state of the reticular cells; inhibition of relay
    cells is scaled by (1 - INH_AROUSAL * arousal).
    cortex_rate: rate (Hz) of the generated layer-6 feedback trains (0 = withdrawn).
    sensory_rate_fn: rate pattern of the generated sensory trains (None = none).
    re_kick: time (ms) of a brief synchronous volley onto the reticular cells.
    generated=False leaves the cortical ports ("l6_<nucleus>", "l6_reticular")
    for the connectome; the "sensory" port is always fed here (it is the world).
    Other ports: "gpi_motor", "gpi_mediodorsal" (basal ganglia output, GABA),
    "cerebellar_motor" (deep nuclear output), "l5_mediodorsal" (driving cortical input)."""
    r = Region("thalamus", seed=seed, threads=threads, box=(300, 300, 150))
    rel = {k: r.pop(f"{k}_relay", relay.Cell, r.count("thalamus", f"{k}_relay")) for k in NUCLEI}
    re = r.pop("reticular", reticular.Cell, r.count("thalamus", "reticular"))
    all_relay = list(rel.values())
    r.arousal_clamps = []                   # (clamp, amplitude at arousal 1)
    for p in all_relay:
        for c in p.cells:
            ic = h.IClamp(c.soma(0.5))
            ic.delay, ic.dur, ic.amp = 0, 1e9, RELAY_AROUSAL_BIAS * arousal
            c.attach(ic)
            r.arousal_clamps.append((ic, RELAY_AROUSAL_BIAS))
    for c in re.cells:                      # awake reticular cells are depolarised and tonic, not bursting
        ic = h.IClamp(c.soma(0.5))
        ic.delay, ic.dur, ic.amp = 0, 1e9, RE_AROUSAL_BIAS * arousal
        c.attach(ic)
        r.arousal_clamps.append((ic, RE_AROUSAL_BIAS))
    r.arousal = arousal

    def set_arousal(a):
        """Change the arousal state (0 sleep-like, 1 awake) during a run."""
        a = float(np.clip(a, 0.0, 1.5))
        for ic, a1 in r.arousal_clamps:
            ic.amp = a1 * a
        r.scale_pathway("reticular->relay (GABA-A)", (1.0 - INH_AROUSAL * a) / (1.0 - INH_AROUSAL * r.arousal))
        r.scale_pathway("reticular->relay (GABA-B)", (1.0 - INH_B_AROUSAL * a) / (1.0 - INH_B_AROUSAL * r.arousal))
        r.scale_pathway("noise->relay", NOISE_FLOOR + (1 - NOISE_FLOOR) * a)
    r.set_arousal = set_arousal

    for p in all_relay:
        r.connect(p, re, k=8, w=0.0015, delay=1.0, label="relay->reticular")
        g = 1.0 - INH_AROUSAL * arousal
        r.connect(re, p, k=8, w=0.001 * g, delay=1.0, kind="I", label="reticular->relay (GABA-A)")
        r.connect(re, p, k=8, w=0.0003 * (1.0 - INH_B_AROUSAL * arousal), delay=1.0, kind="I_slow", target="inh", label="reticular->relay (GABA-B)")
    r.connect(re, re, k=6, w=0.0005, delay=1.0, kind="I", label="reticular->reticular")

    # afferent ports
    for k, p in rel.items():
        r.port(f"l6_{k}", p, w=0.002, k=6, delay=3.0, label=f"cortex_l6->{k}_relay")
    r.port("l6_reticular", re, w=0.003, k=6, delay=3.0, label="cortex_l6->reticular")
    r.port("sensory", rel["sensory"], w=0.006, k=3, delay=1.0, label="sensory->sensory_relay")
    r.port("gpi_motor", rel["motor"], w=GPI_W, k=GPI_K, delay=2.0, kind="I", label="gpi->motor_relay")
    r.port("gpi_mediodorsal", rel["mediodorsal"], w=GPI_W, k=4, delay=2.0, kind="I", label="gpi->mediodorsal_relay")
    r.port("cerebellar_motor", rel["motor"], w=0.003, k=4, delay=2.0, label="deep_nuclear->motor_relay")
    r.port("l5_mediodorsal", rel["mediodorsal"], w=0.003, k=6, delay=3.0, label="cortex_l5->mediodorsal_relay")
    # cortical layer 6 feedback (generated when the region runs alone)
    if generated and cortex_rate > 0:
        l6 = [r.spike_source(Region.poisson_times(r.rng, cortex_rate, 0, tstop)) for _ in range(150)]
        for k in rel:
            r.feed(f"l6_{k}", l6)
        r.feed("l6_reticular", l6)
    # sensory input to the sensory relay
    r.sensory_rate_fn = sensory_rate_fn
    if sensory_rate_fn is not None:
        sens = [r.spike_source(Region.modulated_times(r.rng, sensory_rate_fn, 0, tstop)) for _ in range(100)]
        r.feed("sensory", sens)
    # a synchronous reticular volley to start a spindle
    if re_kick is not None:
        kick = [r.spike_source(re_kick + r.rng.uniform(0, 5, 3)) for _ in range(20)]
        r.drive(re, kick, w=0.004, k=4, delay=0.5, label="kick->reticular")
    # background noise: fluctuating excitation so awake relay cells fire from
    # fluctuations at a few Hz rather than sitting on a knife-edge threshold
    for p in all_relay:
        r.poisson(p, rate=RELAY_NOISE_RATE, w=RELAY_NOISE_W, n_per_cell=2, label="noise->relay")
    r.scale_pathway("noise->relay", NOISE_FLOOR + (1 - NOISE_FLOOR) * arousal)
    r.poisson(re, rate=10.0, w=0.0003, label="noise->reticular")
    return r


# ------------------------------------------------------------------ tests

def _burst_fraction(pop, t0, t1, isi_max=6.0):
    t, ids = pop.spikes(t0, t1)
    n_burst, n = 0, 0
    for i in range(pop.n):
        s = np.sort(t[ids == i])
        if len(s) < 2:
            continue
        isi = np.diff(s)
        n_burst += np.sum(isi < isi_max)
        n += len(isi)
    return n_burst / n if n else np.nan


def _spectrum_peak(edges, rate, fmin=3.0, fmax=30.0):
    x = rate - rate.mean()
    dt = (edges[1] - edges[0]) / 1000.0
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    freqs = np.fft.rfftfreq(len(x), dt)
    band = (freqs >= fmin) & (freqs <= fmax)
    f = freqs[band][np.argmax(spec[band])]
    power_ratio = spec[band].max() / (spec[band].mean() + 1e-12)
    return f, power_ratio


def t_relay_mode(build):
    def sensory_rate_fn(t):
        return 40.0 if (t // 500) % 2 == 1 else 8.0
    r = build(tstop=3000, cortex_rate=8.0, sensory_rate_fn=sensory_rate_fn, arousal=1.0)
    r.run(3000)
    p, re = r.pops["sensory_relay"], r.pops["reticular"]
    good, s = r.health(p, 300, 3000, lo=2, hi=50)
    edges, rate = p.rate_trace(300, 3000, 50)
    target = np.array([sensory_rate_fn(t + 25) for t in edges])
    corr = np.corrcoef(rate, target)[0, 1]
    bf = _burst_fraction(p, 300, 3000)
    gre, sre = r.health(re, 300, 3000, lo=1, hi=80)
    ok = good and corr > 0.7 and bf < 0.3 and gre
    t, ids = p.spikes(300, 3000)
    tr, idr = re.spikes(300, 3000)
    return Result(ok, f"sensory relay {s['mean']:.1f} Hz, correlation with input {fmt(corr)}, burst fraction {fmt(bf)}; reticular {sre['mean']:.1f} Hz",
                  [("raster:sensory relay cells", t, ids), ("rate:sensory relay rate (input 8/40 Hz alternating every 500 ms)", edges, rate),
                   ("raster:reticular cells", tr, idr)])


def t_spindle(build):
    r = build(tstop=3000, cortex_rate=0.0, sensory_rate_fn=None, re_kick=1000.0, arousal=0.0)
    r.run(3000)
    re = r.pops["reticular"]
    rel = r.pops["sensory_relay"]
    rel_all = np.concatenate([r.pops[f"{k}_relay"].rate_trace(1000, 2500, 5)[1] for k in NUCLEI]).reshape(3, -1).mean(0)
    edges = rel.rate_trace(1000, 2500, 5)[0]
    f, ratio = _spectrum_peak(edges, rel_all)
    before = np.mean([r.pops[f"{k}_relay"].rates(300, 1000).mean() for k in NUCLEI])
    hot = edges[(edges > 1050) & (rel_all > 5.0)]                 # bins inside a population burst
    active = (hot[-1] - hot[0]) if len(hot) > 1 else 0.0         # span of the oscillation (ms)
    bf = _burst_fraction(rel, 1000, 2000)
    ok = 7 <= f <= 14 and ratio > 4 and active >= 300 and bf > 0.3
    t, ids = rel.spikes(800, 2500)
    tr, idr = re.spikes(800, 2500)
    return Result(ok, f"after the reticular volley: relay rhythm at {fmt(f, ' Hz')} (peak/mean power {fmt(ratio)}), {active:.0f} ms of oscillation, relay burst fraction {fmt(bf)}; relay {before:.1f} Hz before",
                  [("raster:sensory relay cells (volley at 1000 ms)", t, ids), ("raster:reticular cells", tr, idr),
                   ("rate:relay population rate, 5 ms bins", edges, rel_all)])


TESTS = [
    Test("relay mode under awake-like drive", t_relay_mode, "relay 2-50 Hz, follows sensory input (corr > 0.7), burst fraction < 0.3"),
    Test("spindle when drive is withdrawn", t_spindle, "relay-reticular rhythm 7-14 Hz for >= 300 ms after a reticular volley; relay bursting"),
]
