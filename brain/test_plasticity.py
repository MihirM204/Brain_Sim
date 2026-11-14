"""
Toy check of the corticostriatal eligibility rules (plasticity.py), no NEURON
network: generated spike trains, fake NetCons, a scripted dopamine level.

    python brain/test_plasticity.py

Two inputs onto D1 cells that burst at 40 Hz in 400 ms "trials" (every 2 s),
each followed by a dopamine burst (a rewarded action):
- "constant": fires 10 Hz all the time (like motor / prefrontal L5: no stimulus
  information)
- "stimulus": 6 Hz, 12 Hz during the trials (like the stimulus column)
Per-cell normalisation and the weight bounds are switched off, so the net
credit itself (the drift of the mean weight) is measured.
PASS: with the covariance rule the constant input earns no net credit
(|mean w/w0 - 1| < 0.25 x the stimulus input's gain) while the stimulus input
gains; the pairing rule is printed for comparison (it credits the constant
input). Also printed: the spread of the constant input's weights. The rule's
per-trial noise is about as large as a stimulus input's signal (a 10 Hz input
fires ~4 +/- 2 spikes in a 400 ms response), so with the real bounds
[W_MIN, W_MAX] = [0.2, 3] a long run spreads zero-mean weights toward the
middle of that range.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from brain import plasticity  # noqa: E402

T_END, STEP = 120_000.0, 10.0
TRIALS = [(t, t + 400.0) for t in np.arange(2000.0, T_END - 1000.0, 2000.0)]


class Pop:
    def __init__(self, name, n, gid0, rate_fn, rng):
        self.name, self.n = name, n
        self.gids = np.arange(gid0, gid0 + n)
        tt, ii = [], []
        for i in range(n):
            for a in np.arange(0.0, T_END, 5.0):
                k = rng.poisson(rate_fn(a) * 5.0 / 1000.0)
                tt += list(rng.uniform(a, a + 5.0, k))
                ii += [i] * k
        o = np.argsort(tt)
        self.all_t, self.all_i = np.array(tt)[o], np.array(ii)[o]
        self.spk_t, self.spk_id = [], []
        self._j = 0

    def advance(self, t):
        j = int(np.searchsorted(self.all_t, t, side="right"))
        self.spk_t += list(self.all_t[self._j:j])
        self.spk_id += list(self.gids[0] + self.all_i[self._j:j])
        self._j = j


def in_trial(t):
    return any(a <= t < b for a, b in TRIALS)


class NC:
    def __init__(self, w):
        self.weight = [w]


class Brain:
    def __init__(self, pops_pre, post, rng):
        ncs, meta = [], []
        for pre in pops_pre:
            for j in range(post.n):
                for i in rng.choice(pre.n, 10, replace=False):
                    ncs.append(NC(0.003))
                    meta.append((pre, int(i), post, j))
        self.bg = type("BG", (), {"ncs": {"L.x->L.basal_ganglia:cortex": ncs},
                                  "nc_meta": {"L.x->L.basal_ganglia:cortex": meta}})()
        self.da = type("DA", (), {"level": 1.0})()
        self.bs = type("BS", (), {"mods": {"dopamine": self.da}})()

    def region(self, side, module):
        return self.bg if module == "basal_ganglia" else self.bs


def run(rule, bounded=False):
    rng = np.random.default_rng(3)
    const = Pop("constant", 20, 1000, lambda t: 10.0, rng)
    stim = Pop("stimulus", 20, 2000, lambda t: 12.0 if in_trial(t) else 6.0, rng)
    post = Pop("msn_d1", 10, 3000, lambda t: 40.0 if in_trial(t) else 1.0, rng)
    b = Brain([const, stim], post, rng)
    plasticity.NORM_EVERY = 1e12
    plasticity.W_MIN, plasticity.W_MAX = (0.2, 3.0) if bounded else (-1e9, 1e9)
    L = plasticity.CorticostriatalLearning(b, rule=rule)
    for t in np.arange(STEP, T_END + STEP, STEP):
        for p in (const, stim, post):
            p.advance(t)
        b.da.level = 1.8 if any(b1 <= t < b1 + 300.0 for _, b1 in TRIALS) else 1.0
        L.step(float(t))
    w = L.weights()
    pre = L.pre_key
    c, s = w[pre == id(const)], w[pre == id(stim)]
    return float(c.mean()), float(s.mean()), float(c.std())


def main():
    out = {}
    for rule in ("pairing", "covariance"):
        out[rule] = run(rule)
        print(f"  {rule:<10}  unbounded w/w0: constant input {out[rule][0]:.3f} (sd {out[rule][2]:.3f}), "
              f"stimulus input {out[rule][1]:.3f}")
    cb = run("covariance", bounded=True)
    print(f"  covariance  bounded [0.2, 3]: constant input {cb[0]:.3f} (sd {cb[2]:.3f}), stimulus input {cb[1]:.3f}")
    c, s, _ = out["covariance"]
    ok = s - 1.0 > 0.05 and abs(c - 1.0) < 0.25 * (s - 1.0)
    print(f"  [{'OK ' if ok else 'OUT'}] covariance rule: constant input earns no net credit   "
          f"(constant {c - 1:+.3f} vs stimulus {s - 1:+.3f})")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
