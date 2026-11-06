"""
Cell models shared by every stage.

PyramidalCell  - excitatory, same morphology/channels as stage 1
BasketCell     - inhibitory, compact fast-spiking interneuron
Each cell has a 3D position, a spike detector, and named synapse targets.
"""
import progress  # noqa: F401  (silences NEURON's DISPLAY warning)
from neuron import h

h.load_file("stdrun.hoc")


class _Cell:
    def _discretise(self):
        for sec in self.all:
            sec.Ra, sec.cm = 100, 1
            sec.nseg = max(1, int(sec.L / 40) | 1)

    def set_position(self, x, y, z):
        self.x, self.y, self.z = x, y, z

    def n_compartments(self):
        return sum(sec.nseg for sec in self.all)

    def spike_detector(self, threshold=-20):
        nc = h.NetCon(self.soma(0.5)._ref_v, None, sec=self.soma)
        nc.threshold = threshold
        return nc


class PyramidalCell(_Cell):
    kind = "E"

    def __init__(self, gid=0):
        self.gid = gid
        self.soma = h.Section(name="soma", cell=self)
        self.axon = h.Section(name="axon", cell=self)
        self.apic = h.Section(name="apic", cell=self)
        self.tufts = [h.Section(name=f"tuft{i}", cell=self) for i in range(2)]
        self.basal = [h.Section(name=f"basal{i}", cell=self) for i in range(3)]

        self.soma.L = self.soma.diam = 20
        self.axon.L, self.axon.diam = 800, 1.0
        self.apic.L, self.apic.diam = 500, 3.0
        for t in self.tufts:
            t.L, t.diam = 250, 1.5
        for b in self.basal:
            b.L, b.diam = 200, 1.5

        self.axon.connect(self.soma(0))
        self.apic.connect(self.soma(1))
        for t in self.tufts:
            t.connect(self.apic(1))
        for b in self.basal:
            b.connect(self.soma(0.5))

        self.all = [self.soma, self.axon, self.apic, *self.tufts, *self.basal]
        self._discretise()

        for sec in (self.soma, self.axon, self.apic):
            sec.insert("hh")
        for seg in self.apic:
            seg.hh.gnabar, seg.hh.gkbar = 0.04, 0.012
        for sec in [*self.tufts, *self.basal]:
            sec.insert("pas")
            for seg in sec:
                seg.pas.g, seg.pas.e = 1e-4, -65

    # where incoming synapses land
    def exc_targets(self):
        return [b(0.5) for b in self.basal] + [self.apic(0.3)]

    def inh_targets(self):
        return [self.soma(0.5)]


class BasketCell(_Cell):
    """Fast-spiking interneuron: small soma, two short active dendrites."""
    kind = "I"

    def __init__(self, gid=0):
        self.gid = gid
        self.soma = h.Section(name="soma", cell=self)
        self.dend = [h.Section(name=f"dend{i}", cell=self) for i in range(2)]
        self.soma.L = self.soma.diam = 12
        for d in self.dend:
            d.L, d.diam = 150, 1.2
            d.connect(self.soma(1))
        self.all = [self.soma, *self.dend]
        self._discretise()
        for sec in self.all:
            sec.insert("hh")
            for seg in sec:
                seg.hh.gkbar = 0.054   # faster repolarisation -> higher rates
        for d in self.dend:
            for seg in d:
                seg.hh.gnabar = 0.06

    def exc_targets(self):
        return [d(0.5) for d in self.dend]

    def inh_targets(self):
        return [self.soma(0.5)]
