"""
Base class for every cell in the library.

A cell is a small tree of NEURON sections. Subclasses implement build():
create sections with self.sec(...), then add channels with self.insert(...).
Everything else (discretisation, spike detection, bookkeeping) is shared.
"""
from neuron import h

h.load_file("stdrun.hoc")
h.celsius = 36.0          # mammalian body temperature; channel rates depend on it

DEFAULT_RA = 150.0        # ohm cm, axial resistance
DEFAULT_CM = 1.0          # uF/cm2


class Cell:
    name = "cell"
    kind = "E"            # "E" excitatory or "I" inhibitory: what its output does
    seg_len = 40.0        # um per compartment (odd nseg enforced)

    def __init__(self, gid=0):
        self.gid = gid
        self.all = []
        self._fixed = set()
        self.attached = []    # synapses, stimulators, NetCons that live on this cell
        self.soma = None
        self.build()
        if self.soma is None:
            raise ValueError(f"{self.name}: build() must create a section named 'soma'")
        self._discretise()
        self.set_position(0.0, 0.0, 0.0)

    # ------------------------------------------------------------ building
    def build(self):
        raise NotImplementedError

    def sec(self, name, L, diam, parent=None, loc=1.0, nseg=None, Ra=DEFAULT_RA, cm=DEFAULT_CM):
        """Create a section and attach it to `parent` at `loc` (0..1)."""
        s = h.Section(name=name, cell=self)
        s.L, s.diam, s.Ra, s.cm = L, diam, Ra, cm
        if nseg is not None:
            s.nseg = nseg
            self._fixed.add(name)
        if parent is not None:
            s.connect(parent(loc))
        self.all.append(s)
        if name == "soma":
            self.soma = s
        setattr(self, name, s) if not hasattr(self, name) else None
        return s

    def insert(self, secs, mech, **params):
        """Insert a mechanism in one section or a list, setting its parameters."""
        if not isinstance(secs, (list, tuple)):
            secs = [secs]
        for s in secs:
            s.insert(mech)
            for seg in s:
                m = getattr(seg, mech)
                for k, val in params.items():
                    setattr(m, k, val)

    def passive(self, secs, g=1e-4, e=-65.0):
        self.insert(secs, "pas", g=g, e=e)

    def _discretise(self):
        for s in self.all:
            if s.name().split(".")[-1] in self._fixed:
                continue
            s.nseg = max(1, int(s.L / self.seg_len) | 1)

    # ----------------------------------------------------------- utilities
    def set_position(self, x, y, z):
        self.x, self.y, self.z = x, y, z

    def n_compartments(self):
        return sum(s.nseg for s in self.all)

    def spike_detector(self, threshold=-20.0):
        nc = h.NetCon(self.soma(0.5)._ref_v, None, sec=self.soma)
        nc.threshold = threshold
        self.attached.append(nc)
        return nc

    def attach(self, *objs):
        """Keep point processes / NetCons alive exactly as long as the cell.
        Dropping a cell while something still points at its sections crashes NEURON."""
        self.attached.extend(objs)
        return objs

    def __del__(self):
        # point processes and NetCons go first, then the sections
        try:
            self.attached.clear()
        except Exception:
            pass

    # where incoming synapses land; subclasses refine these
    def exc_targets(self):
        return [self.soma(0.5)]

    def inh_targets(self):
        return [self.soma(0.5)]

    def describe(self):
        return (f"{self.name}: {len(self.all)} sections, {self.n_compartments()} compartments, "
                + ", ".join(f"{s.name().split('.')[-1]} {s.L:.0f}x{s.diam:.1f}um" for s in self.all))
