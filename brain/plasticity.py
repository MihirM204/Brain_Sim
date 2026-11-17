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

Applied in Python to the NetCons of the cortex -> D1 / D2 pathways, with one of two
eligibility rules (RULE, or rule= in the constructor):
  "covariance" (default from 14 Nov 2026): a true covariance of the two cells' rates,
    e  <- e * exp(-dt / TAU_E) + A_COV * (r_pre - <r_pre>) * (r_post - <r_post>) * dt / 1000
    r: rate smoothed over TAU_R; <r>: its running mean over TAU_BAR. An input firing at
    a constant rate has r_pre - <r_pre> ~ 0 on average, so it earns no net credit
    however hard its target fires (the old rule let motor and prefrontal inputs, which
    carry no stimulus information, learn a side bias: PLAN step 2, diagnostic (i)).
  "pairing" (before 14 Nov 2026):
    e  <- e * exp(-dt / TAU_E) + A_PLUS * (pairings within TAU_PAIR ms - this synapse's usual pairings)
    w  <- w + ETA * w0 * e * (dopamine level - tonic level) * sign   (+1 for D1, -1 for D2)
where the tonic level is the dopamine level smoothed over TAU_TONIC: the
striatum reads the phasic burst or dip against the current background,
not against a fixed value, so a slow drift in tonic dopamine is not
mistaken for a run of punishments.
with w kept in [W_MIN, W_MAX] * w0, and a slow normalisation of each
cell's total input, so learning redistributes strength rather than
inflating it.
"""
import numpy as np

TAU_E = 1000.0        # ms, eligibility decay
TAU_PAIR = 30.0       # ms, a post spike this long after a pre spike counts as a pairing
A_PLUS = 1.0          # eligibility per pairing
ETA = 0.08            # weight change per unit eligibility per unit dopamine deviation per 100 ms
W_MIN, W_MAX = 0.2, 3.0
DEAD_BAND = 0.25      # |level - tonic| below this is "as expected" (tonic fluctuation): no learning
TAU_BAR = 20000.0     # ms, running average of each synapse's pairing rate (the covariance baseline)
TAU_TONIC = 10000.0   # ms, time scale of the tonic (background) dopamine level the phasic signal is read against
NORM_EVERY = 500.0    # ms
RULE = "covariance"   # eligibility rule: "covariance" or "pairing" (see the docstring)
TAU_R = 50.0          # ms, rate estimate for the covariance rule
A_COV = 0.08          # eligibility per (Hz x Hz x s). 0.04 was set so a stimulus input gains as much as under the pairing rule;
                      # x2 learned in the bench (Checkpoint 3b; PLAN S-A, 16 Nov 2026: 87/79/96% with the measured input)
                      # (toy check, test_plasticity.py: at 0.1 it gained 2.4x more), so the two rules learn equally fast


class CorticostriatalLearning:
    def __init__(self, brain, side="L", eta=ETA, rule=None):
        self.b, self.side, self.eta = brain, side, eta
        self.rule = rule or RULE
        assert self.rule in ("covariance", "pairing"), self.rule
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
        self.base = self.w0.copy()     # w0 x the cell's homeostatic gain (HomeostaticScaling); = w0 without it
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
        # covariance rule: per-cell rate (fast) and its running mean (slow), all pops in one vector
        self._off, off = {}, 0
        for k, pop in self.pops.items():
            self._off[k] = off
            off += pop.n
        self.r = np.zeros(off)
        self.rbar = None                    # set from the first rates (no start-up credit)
        self.gpre = np.array([self._off[k] for k in self.pre_key]) + self.pre_idx
        self.gpost = np.array([self._off[k] for k in self.post_key]) + self.post_idx
        self.pbar = np.zeros(self.n)   # expected pairings per step, per synapse
        self._seen = {k: 0 for k in self.pops}
        self._recent = {k: (np.zeros(0), np.zeros(0, dtype=int)) for k in self.pops}
        self._last_t = 0.0
        self._last_norm = 0.0
        self.t_enable = 500.0     # ignore the start-up transient of the dopamine level
        self.tonic = 1.0          # slow estimate of the background dopamine level
        self.log = []         # (t, mean eligibility, mean w/w0 D1, mean w/w0 D2, dopamine level)

    def _update_recent(self, t, dt):
        counts = np.zeros(len(self.r))
        for k, pop in self.pops.items():
            n = len(pop.spk_t)
            s0 = self._seen[k]
            self._seen[k] = n
            bt, bi = self._recent[k]
            if n > s0:
                ts = np.array(pop.spk_t)[s0:n]
                ids = np.array(pop.spk_id).astype(int)[s0:n] - pop.gids[0]
                np.add.at(counts, self._off[k] + ids, 1.0)
                bt, bi = np.concatenate([bt, ts]), np.concatenate([bi, ids])
            keep = bt > t - TAU_PAIR - dt
            self._recent[k] = (bt[keep], bi[keep])
        # smoothed rates (Hz) for the covariance rule
        self.r = self.r * np.exp(-dt / TAU_R) + counts * (1000.0 / TAU_R)

    def step(self, t):
        dt = t - self._last_t
        if dt <= 0:
            return
        self._last_t = t
        self._update_recent(t, dt)
        if t < self.t_enable:
            return
        self.e *= np.exp(-dt / TAU_E)
        if self.rule == "covariance":
            if self.rbar is None:
                self.rbar, self._t_bar = self.r.copy(), t
            # running mean: cumulative until the run is TAU_BAR old, exponential after (a single
            # noisy start-up sample as the initial mean biased r - <r> for ~TAU_BAR, and so gave
            # constant inputs net credit: toy check, test_plasticity.py)
            a = max(1.0 - np.exp(-dt / TAU_BAR), dt / (t - self._t_bar + dt))
            self.rbar += a * (self.r - self.rbar)
            dr = self.r - self.rbar
            self.e += A_COV * dr[self.gpre] * dr[self.gpost] * (dt / 1000.0)
        else:
            self._pairing(t, dt)
        self._learn(t, dt)

    def _pairing(self, t, dt):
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
        pairs_now = np.zeros(self.n)
        for i in np.where(active_pre & active_post)[0]:
            pt, pi = self._recent[self.pre_key[i]]
            qt, qi = self._recent[self.post_key[i]]
            pre_t = pt[pi == self.pre_idx[i]]
            post_t = qt[qi == self.post_idx[i]]
            d = post_t[None, :] - pre_t[:, None]
            new = (post_t[None, :] > t - dt)               # count each pairing once: when the post spike is new
            pairs_now[i] = np.sum((d > 0) & (d <= TAU_PAIR) & new)
        # covariance rule: eligibility is the pairing rate above or below this synapse's own
        # running average, so the background pairings every synapse gets all the time
        # (cells fire at ~5 Hz everywhere) carry no credit; only the extra pairings on the
        # stimulus columns and the chosen channel do, and a synapse quieter than usual
        # gets negative eligibility (Loewenstein & Seung 2006)
        self.e += A_PLUS * (pairs_now - self.pbar)
        self.pbar += (1.0 - np.exp(-dt / TAU_BAR)) * (pairs_now - self.pbar)

    def _learn(self, t, dt):
        # dopamine turns eligibility into weight change
        self.tonic += (1.0 - np.exp(-dt / TAU_TONIC)) * (self.da.level - self.tonic)
        dev = self.da.level - self.tonic
        if abs(dev) > DEAD_BAND:
            idx = np.where(np.abs(self.e) > 1e-3)[0]
            if len(idx):
                dw = self.eta * self.e[idx] * dev * self.sign[idx] * (dt / 100.0) * self.base[idx]
                for j, i in enumerate(idx):
                    nc = self.ncs[i]
                    nc.weight[0] = float(np.clip(nc.weight[0] + dw[j], W_MIN * self.base[i], W_MAX * self.base[i]))
        if t - self._last_norm >= NORM_EVERY:
            self._last_norm = t
            self._normalise()
            w = self.weights()
            d1 = self.sign > 0
            self.log.append((t, float(self.e.mean()), float(w[d1].mean()), float(w[~d1].mean()), self.da.level))

    def weights(self):
        """w / baseline: what learning has done (the homeostatic gain, if any, divided out)."""
        return np.array([nc.weight[0] for nc in self.ncs]) / self.base

    def _normalise(self):
        """Keep each striatal cell's total cortical input near its baseline (the starting total, times the
        cell's homeostatic gain when HomeostaticScaling runs: learning redistributes, homeostasis sets the total)."""
        w = np.array([nc.weight[0] for nc in self.ncs])
        key = self.post_key * 100000 + self.post_idx
        for kk in np.unique(key):
            m = key == kk
            tot0, tot = self.base[m].sum(), w[m].sum()
            if tot > 0:
                f = 1.0 + 0.1 * (tot0 / tot - 1.0)
                for i in np.where(m)[0]:
                    self.ncs[i].weight[0] *= f

    def mapping(self, pre_pop, pre_groups, post_channels):
        """Mean w/w0 from each group of pre cells (e.g. the sensory L5 columns
        for stimulus A and B) onto the D1 and D2 cells of each channel: a
        table of what has been learned. Returns {(group, channel): (d1, d2)}."""
        w = self.weights()
        out = {}
        for gi, g in enumerate(pre_groups):
            pre = (self.pre_key == id(pre_pop)) & np.isin(self.pre_idx, g)
            for ci, ch in enumerate(post_channels):
                for name, sgn in (("d1", 1.0), ("d2", -1.0)):
                    m = pre & (self.sign == sgn) & np.isin(self.post_idx, ch[name])
                    out[(gi, ci, name)] = float(w[m].mean()) if m.any() else float("nan")
        return out

    def summary(self):
        w = self.weights()
        d1 = self.sign > 0
        return dict(n=self.n, d1=float(w[d1].mean()), d2=float(w[~d1].mean()), spread=float(w.std()))


# ---------------------------------------------------------------- homeostatic synaptic scaling
# (review 17 Nov 2026, 00:55) Each action-channel MSN slowly scales all its cortical synapses, multiplicatively,
# toward a target rate: up when it has been too quiet, down when too active (Turrigiano 1998). Learned differences
# between a cell's synapses are kept; the gate's operating point becomes a set point the circuit steers to, whatever
# the cortex delivers. Independent of dopamine. The go-cue (thalamostriatal) synapses are not scaled.
# Targets: the whole-trial mean rate of action-channel D1 and D2 cells in the S-A bench run that passed (P1, rule
# (ii), 3 seeds: D1 3.42-3.63, D2 2.97-3.14 Hz, from window and rest rates over a 1300 ms trial); not tuned.
HOMEO_TARGET = {"msn_d1": 3.5, "msn_d2": 3.0}   # Hz, whole-trial mean per cell
HOMEO_ETA = 0.05          # gain change per trial per unit relative rate error
HOMEO_TAU = 20.0          # trials, the running average of each cell's rate
HOMEO_MAX_STEP = 0.03     # at most 3% gain change per trial
HOMEO_G = (0.5, 3.0)      # gain bounds
HOMEO_SETTLE = dict(tau=4.0, max_step=0.10, eta=0.2)    # fast, for the settling ("maturation") phase only
                          # (0.15 / 0.4 overshot and oscillated: gains 1.0 -> 1.57 -> 1.07 -> 1.40 in 20 mini-trials)
HOMEO_SETTLE_ITI = 300.0  # ms: settling mini-trials (stimulus, go cue, a 300 ms gap, no outcome period: 1000 ms cycle)
HOMEO_TARGET_SHORT = {"msn_d1": 4.37, "msn_d2": 3.40}   # Hz, the same S-A rates over the 1000 ms mini-trial cycle
HOMEO_TARGET_WIN = {"msn_d1": 9.77, "msn_d2": 5.74}   # Hz, the response-window rate (go cue .. +400 ms), mean of
                          # both action channels, in the S-A pass (3 seeds: D1 9.43-10.04, D2 5.62-5.88). With the
                          # whole-cycle target the cells met it by firing at rest (review 13:55: then target the window)
HOMEO_SETTLED_TOL = 0.02  # switch to the slow rate once the mean gains move < 2% per trial (2 trials in a row)


class HomeostaticScaling:
    def __init__(self, bg, learner=None, channels=(0, 2), target=None, g_init=None):
        """bg: the basal-ganglia region; learner: a CorticostriatalLearning on the same synapses (its baselines
        follow the gains). g_init: {"msn_d1": array, "msn_d2": array} starting gains per action-channel cell
        (settled values written into the model), applied at once."""
        self.bg, self.learner = bg, learner
        self.target = dict(target or HOMEO_TARGET)
        self.cells = {nm: np.concatenate([np.asarray(bg.channels[c][nm]) for c in channels]) for nm in ("msn_d1", "msn_d2")}
        self.g = {nm: np.ones(len(v)) for nm, v in self.cells.items()}
        self.ravg = {nm: None for nm in self.cells}
        pos = {nm: {int(j): k for k, j in enumerate(v)} for nm, v in self.cells.items()}
        self.syn = {nm: [] for nm in self.cells}       # (NetCon, cell position, learner index or -1)
        lidx = {id(nc): i for i, nc in enumerate(learner.ncs)} if learner is not None else {}
        for label, lst in bg.ncs.items():
            if not label.endswith("basal_ganglia:cortex"):
                continue
            for nc, m in zip(lst, bg.nc_meta[label]):
                nm = m[2].name
                if nm in pos and int(m[3]) in pos[nm]:
                    self.syn[nm].append((nc, pos[nm][int(m[3])], lidx.get(id(nc), -1)))
        self.params = dict(eta=HOMEO_ETA, tau=HOMEO_TAU, max_step=HOMEO_MAX_STEP)
        self.history = []
        if g_init is not None:
            for nm in self.cells:
                self._apply(nm, np.clip(np.asarray(g_init[nm], float), *HOMEO_G))

    def _apply(self, nm, g_new):
        f = g_new / self.g[nm]
        for nc, k, li in self.syn[nm]:
            nc.weight[0] *= f[k]
            if li >= 0:
                self.learner.base[li] *= f[k]
        self.g[nm] = g_new

    def update(self, t0, t1):
        """Once per trial: each cell's mean rate over [t0, t1) feeds its running average; the gain moves toward
        the target by at most max_step."""
        p = self.params
        out = {}
        for nm, idx in self.cells.items():
            r = np.asarray(self.bg.pops[nm].rates(t0, t1))[idx]
            self.ravg[nm] = r.copy() if self.ravg[nm] is None else self.ravg[nm] + (r - self.ravg[nm]) / p["tau"]
            f = 1.0 + p["eta"] * (self.target[nm] - self.ravg[nm]) / self.target[nm]
            f = np.clip(f, 1.0 - p["max_step"], 1.0 + p["max_step"])
            self._apply(nm, np.clip(self.g[nm] * f, *HOMEO_G))
            out[nm] = (float(r.mean()), float(self.ravg[nm].mean()), float(self.g[nm].mean()))
        self.history.append(out)
        return out

    def settled(self, n=5, tol=0.01):
        """True when the mean gains moved less than tol (relative) over each of the last n trials."""
        if len(self.history) <= n:
            return False
        h = self.history[-(n + 1):]
        return all(abs(h[i + 1][nm][2] / h[i][nm][2] - 1.0) < tol for i in range(n) for nm in self.cells)
