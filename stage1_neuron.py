"""
Stage 1: a single multi-compartment pyramidal-style neuron in NEURON.

Morphology: soma, axon, 3 basal dendrites, 1 apical trunk with 2 tufts.
Channels:   Hodgkin-Huxley (Na/K/leak) in soma + axon, weaker active
            channels in the apical trunk, passive basal dendrites.
Experiments:
  1. Current injection at the soma  -> action potentials, back-propagation
  2. Synaptic input at a distal tuft -> dendritic attenuation
  3. f-I curve (firing rate vs injected current)
  4. Cost benchmark -> how far this scales on your machine

Run:  pip install neuron matplotlib
      python stage1_neuron.py
"""
import time
import progress  # noqa: F401  (silences NEURON's DISPLAY warning)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from neuron import h

h.load_file("stdrun.hoc")


class PyramidalCell:
    def __init__(self, gid=0):
        self.gid = gid
        self.soma = h.Section(name="soma", cell=self)
        self.axon = h.Section(name="axon", cell=self)
        self.apic = h.Section(name="apic", cell=self)
        self.tufts = [h.Section(name=f"tuft{i}", cell=self) for i in range(2)]
        self.basal = [h.Section(name=f"basal{i}", cell=self) for i in range(3)]

        # geometry (microns)
        self.soma.L = self.soma.diam = 20
        self.axon.L, self.axon.diam = 800, 1.0
        self.apic.L, self.apic.diam = 500, 3.0
        for t in self.tufts:
            t.L, t.diam = 250, 1.5
        for b in self.basal:
            b.L, b.diam = 200, 1.5

        # topology
        self.axon.connect(self.soma(0))
        self.apic.connect(self.soma(1))
        for t in self.tufts:
            t.connect(self.apic(1))
        for b in self.basal:
            b.connect(self.soma(0.5))

        self.all = [self.soma, self.axon, self.apic, *self.tufts, *self.basal]

        # passive properties + discretisation (d_lambda-ish: ~1 segment / 40 um)
        for sec in self.all:
            sec.Ra = 100
            sec.cm = 1
            sec.nseg = max(1, int(sec.L / 40) | 1)  # odd number of segments

        # active channels
        for sec in (self.soma, self.axon):
            sec.insert("hh")
        self.apic.insert("hh")
        for seg in self.apic:
            seg.hh.gnabar = 0.04   # weaker dendritic Na
            seg.hh.gkbar = 0.012
        for sec in [*self.tufts, *self.basal]:
            sec.insert("pas")
            for seg in sec:
                seg.pas.g = 1e-4
                seg.pas.e = -65

    def n_compartments(self):
        return sum(sec.nseg for sec in self.all)


def run(tstop):
    h.finitialize(-65)
    h.continuerun(tstop)


cell = PyramidalCell()
print(f"Compartments in one cell: {cell.n_compartments()}")

# --- Experiment 1 + 2: somatic current, then distal synapse ---------------
stim = h.IClamp(cell.soma(0.5))
stim.delay, stim.dur, stim.amp = 20, 60, 0.4  # nA

syn = h.ExpSyn(cell.tufts[0](0.9))
syn.tau, syn.e = 2, 0
ns = h.NetStim()
ns.start, ns.number, ns.interval = 120, 5, 5
nc = h.NetCon(ns, syn)
nc.weight[0] = 0.02  # uS

rec = {name: h.Vector().record(seg._ref_v) for name, seg in {
    "soma": cell.soma(0.5),
    "axon (end)": cell.axon(1),
    "apical (mid)": cell.apic(0.5),
    "tuft (distal)": cell.tufts[0](0.9),
}.items()}
t = h.Vector().record(h._ref_t)
h.dt = 0.025
run(200)
# snapshot traces now (the recording vectors keep recording in later runs)
t_snap = t.as_numpy().copy()
v_snap = {k: v.as_numpy().copy() for k, v in rec.items()}
for v in [*rec.values(), t]:
    v.play_remove()
rec.clear()

# --- Experiment 3: f-I curve ----------------------------------------------
nc.weight[0] = 0
spikes = h.Vector()
sd = h.NetCon(cell.soma(0.5)._ref_v, None, sec=cell.soma)
sd.threshold = -20  # soma spikes peak lower than axon spikes
sd.record(spikes)
stim.delay, stim.dur = 0, 1000
currents = [0.05 * i for i in range(0, 17)]
rates = []
for amp in currents:
    stim.amp = amp
    spikes.resize(0)
    run(1000)
    rates.append(len(spikes))
stim.amp = 0

# --- Plot ------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5),
                         gridspec_kw={"width_ratios": [2, 1]})
for name, v in v_snap.items():
    axes[0].plot(t_snap, v, label=name, lw=1)
axes[0].axvspan(20, 80, color="gray", alpha=0.1)
axes[0].axvspan(120, 145, color="orange", alpha=0.1)
axes[0].text(22, 52, "soma current", fontsize=8)
axes[0].text(122, 45, "distal synapses", fontsize=8)
axes[0].set(xlabel="time (ms)", ylabel="membrane potential (mV)",
            title="Voltage at four locations in one neuron", ylim=(-85, 60))
axes[0].legend(fontsize=8, loc="lower right")
axes[1].plot(currents, rates, "o-")
axes[1].set(xlabel="injected current (nA)", ylabel="firing rate (Hz)",
            title="f-I curve")
plt.tight_layout()
plt.savefig("stage1_neuron.png", dpi=130)
print("Saved stage1_neuron.png")
print("f-I:", dict(zip([round(c, 2) for c in currents], rates)))

# --- Experiment 4: cost benchmark -------------------------------------------
N = 200
cells = [PyramidalCell(i) for i in range(N)]
drives = []
for c in cells:
    s = h.IClamp(c.soma(0.5)); s.delay, s.dur, s.amp = 0, 1e9, 0.3
    drives.append(s)
h.cvode_active(0)
t0 = time.perf_counter()
run(1000)  # 1 s of biological time
wall = time.perf_counter() - t0
per_cell = wall / (N + 1)
print(f"\nBenchmark: {N + 1} cells x 1 s biological time -> {wall:.2f} s wall clock")
print(f"  ~{per_cell * 1000:.1f} ms of compute per cell per simulated second (1 core)")
for target in (1e4, 1e6, 86e9):
    secs = per_cell * target
    print(f"  {target:>8.0e} cells, 1 core: {secs / 3600:,.1f} hours per simulated second")
