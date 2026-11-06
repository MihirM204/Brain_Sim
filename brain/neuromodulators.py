"""
Neuromodulator signals. Dopamine, noradrenaline, serotonin and
acetylcholine cells do not act through ordinary synapses: their few
cells release transmitter into the tissue of whole regions. The model
turns each group's firing rate into one slow, region-wide signal:

    level(t) = smoothed population rate / baseline rate

so level = 1 at rest, > 1 when the group is driven, < 1 when it is
silenced. Target regions register `effects`: functions of the level that
scale chosen channels or synapse weights, applied every chunk of the run.

    da = Modulator("dopamine", pop, baseline=3.5, tau=500)
    region.callbacks.append(da.update)
    da.add_effect(lambda level: set_striatal_gain(level))
"""
import numpy as np


class Modulator:
    def __init__(self, name, pop, baseline, tau=500.0, floor=0.0, ceiling=3.0):
        self.name, self.pop, self.baseline, self.tau = name, pop, baseline, tau
        self.floor, self.ceiling = floor, ceiling
        self.level = 1.0
        self.rate = baseline
        self._last_t = 0.0
        self._last_n = 0
        self.trace = []           # (t, rate, level)
        self.effects = []

    def add_effect(self, fn):
        self.effects.append(fn)

    def update(self, t):
        """Called every chunk of the run with the current time (ms)."""
        n = len(self.pop.spk_t)
        dt = t - self._last_t
        if dt <= 0:
            return
        inst = (n - self._last_n) / self.pop.n / (dt / 1000.0)
        a = 1.0 - np.exp(-dt / self.tau)
        self.rate += a * (inst - self.rate)
        self.level = float(np.clip(self.rate / self.baseline, self.floor, self.ceiling))
        self._last_t, self._last_n = t, n
        self.trace.append((t, self.rate, self.level))
        for fn in self.effects:
            fn(self.level)

    def levels(self):
        a = np.array(self.trace) if self.trace else np.zeros((0, 3))
        return a[:, 0], a[:, 1], a[:, 2]
