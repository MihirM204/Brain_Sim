"""
Dopamine-gated learning at the cortex -> striatum synapses: the brain's
reinforcement-learning rule (the "three-factor" rule).

A corticostriatal synapse is not changed by pre- and postsynaptic spiking
alone. Coincident activity leaves an *eligibility trace* on the synapse
that decays over about a second; the trace becomes a lasting weight
change only when dopamine arrives - a burst above baseline for an
unexpected reward, a dip below it for a disappointment (Schultz's reward
prediction error). The sign depends on the receptor: D1 synapses (direct
path, "go") strengthen with a burst and weaken with a dip; D2 synapses
(indirect path, "no-go") do the opposite (Shen et al. 2008). So an action
just taken and then rewarded becomes easier to take again in that
context, and one that was punished becomes harder.

    learner = CorticostriatalLearning(brain, side="L")
    brain.run(t, callbacks=[learner.step])      # every chunk of the run

Applied in Python to the NetCons of the cortex -> D1 / D2 pathways:
    e  <- e * exp(-dt / TAU_E) + A_PLUS * (pre-post pairings within TAU_PAIR ms)
    w  <- w + ETA * w0 * e * (dopamine level - 1) * sign      (+1 for D1, -1 for D2)
with w kept in [W_MIN, W_MAX] * w0, and a slow normalisation of each
cell's total input, so learning redistributes strength rather than
inflating it.
"""
import numpy as np

TAU_E = 1000.0        # ms, eligibility decay
TAU_PAIR = 30.0       # ms, a post spike this long after a pre spike counts as a pairing
A_PLUS = 1.0          # eligibility per pairing
ETA = 0.02            # weight change per unit eligibility per unit dopamine deviation per 100 ms
W_MIN, W_MAX = 0.2, 3.0
DEAD_BAND = 0.25      # |level - 1| below this is "as expected" (tonic fluctuation): no learning
NORM_EVERY = 500.0    # ms


class CorticostriatalLearning:
    def __init__(self, brain, side="L", eta=ETA):
        self.b, self.side, self.eta = brain, side, eta
        bg = brain.region(side, "basal_ganglia")
        self.da = brain.region("M", "brainstem").mods["dopamine"]
        ncs, meta = [], []
        for label, lst in bg.ncs.items():
            if label.endswith("basal_ganglia:cortex"):
                for nc, m in zip(lst, bg.nc_meta[label]):
                    if m[2].name in ("msn_d1", "msn_d2"):
                        ncs.append(nc)
                        meta.append(m)
        self.ncs = ncs
        self.n = len(ncs)
        self.w0 = np.array([nc.weight[0] for nc in ncs])
        self.sign = np.array([1.0 if m[2].name == "msn_d1" else -1.0 for m in meta])
        self.pops = {}
        for m in meta:
            self.pops.setdefault(id(m[0]), m[0])
            self.pops.setdefault(id(m[2]), m[2])
        self.pre_key = np.array([id(m[0]) for m in meta])
        self.pre_idx = np.array([m[1] for m in meta])
        self.post_key = np.array([id(m[2]) for m in meta])
        self.post_idx = np.array([m[3] for m in meta])
        self.e = np.zeros(self.n)
        self._seen = {k: 0 for k in self.pops}
        self._recent = {k: (np.zeros(0), np.zeros(0, dtype=int)) for k in self.pops}
        self._last_t = 0.0
        self._last_norm = 0.0
        self.t_enable = 500.0     # ignore the start-up transient of the dopamine level
        self.log = []         # (t, mean eligibility, mean w/w0 D1, mean w/w0 D2, dopamine level)

    def _update_recent(self, t, dt):
        for k, pop in self.pops.items():
            n = len(pop.spk_t)
            s0 = self._seen[k]
            self._seen[k] = n
            bt, bi = self._recent[k]
            if n > s0:
                ts = np.array(pop.spk_t)[s0:n]
                ids = np.array(pop.spk_id).astype(int)[s0:n] - pop.gids[0]
                bt, bi = np.concatenate([bt, ts]), np.concatenate([bi, ids])
            keep = bt > t - TAU_PAIR - dt
            self._recent[k] = (bt[keep], bi[keep])

    def step(self, t):
        dt = t - self._last_t
        if dt <= 0:
            return
        self._last_t = t
        self._update_recent(t, dt)
        if t < self.t_enable:
            return
        self.e *= np.exp(-dt / TAU_E)
        # synapses whose pre AND post cells spiked within the window: pairings
        active_pre = np.zeros(self.n, dtype=bool)
        active_post = np.zeros(self.n, dtype=bool)
        for k in self.pops:
            bt, bi = self._recent[k]
            if len(bi) == 0:
                continue
            cells = np.unique(bi)
            active_pre |= (self.pre_key == k) & np.isin(self.pre_idx, cells)
            active_post |= (self.post_key == k) & np.isin(self.post_idx, cells)
        for i in np.where(active_pre & active_post)[0]:
            pt, pi = self._recent[self.pre_key[i]]
            qt, qi = self._recent[self.post_key[i]]
            pre_t = pt[pi == self.pre_idx[i]]
            post_t = qt[qi == self.post_idx[i]]
            d = post_t[None, :] - pre_t[:, None]
            new = (post_t[None, :] > t - dt)               # count each pairing once: when the post spike is new
            pairs = int(np.sum((d > 0) & (d <= TAU_PAIR) & new))
            if pairs:
                self.e[i] += A_PLUS * pairs
        # dopamine turns eligibility into weight change
        dev = self.da.level - 1.0
        if abs(dev) > DEAD_BAND:
            idx = np.where(self.e > 1e-3)[0]
            if len(idx):
                dw = self.eta * self.e[idx] * dev * self.sign[idx] * (dt / 100.0) * self.w0[idx]
                for j, i in enumerate(idx):
                    nc = self.ncs[i]
                    nc.weight[0] = float(np.clip(nc.weight[0] + dw[j], W_MIN * self.w0[i], W_MAX * self.w0[i]))
        if t - self._last_norm >= NORM_EVERY:
            self._last_norm = t
            self._normalise()
            w = self.weights()
            d1 = self.sign > 0
            self.log.append((t, float(self.e.mean()), float(w[d1].mean()), float(w[~d1].mean()), self.da.level))

    def weights(self):
        return np.array([nc.weight[0] for nc in self.ncs]) / self.w0

    def _normalise(self):
        """Keep each striatal cell's total cortical input near its starting value."""
        w = np.array([nc.weight[0] for nc in self.ncs])
        key = self.post_key * 100000 + self.post_idx
        for kk in np.unique(key):
            m = key == kk
            tot0, tot = self.w0[m].sum(), w[m].sum()
            if tot > 0:
                f = 1.0 + 0.1 * (tot0 / tot - 1.0)
                for i in np.where(m)[0]:
                    self.ncs[i].weight[0] *= f

    def summary(self):
        w = self.weights()
        d1 = self.sign > 0
        return dict(n=self.n, d1=float(w[d1].mean()), d2=float(w[~d1].mean()), spread=float(w.std()))
