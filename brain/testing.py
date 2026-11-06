"""
Tools for testing one cell at a time: current-clamp protocols, spike-train
features, and a small test framework.

A cell module defines TESTS as a list of Test objects. Each Test has a
run(cell) function that returns a Result: passed, a one-line detail, and
traces to plot. run_cell.py executes them and draws the figure.
"""
import numpy as np
from neuron import h


class Result:
    def __init__(self, passed, detail, traces=(), extra=None):
        self.passed, self.detail, self.traces, self.extra = passed, detail, list(traces), extra or {}


class Test:
    def __init__(self, name, run, expect):
        self.name, self.run, self.expect = name, run, expect


# ----------------------------------------------------------------- protocol
def clamp(cell, steps, tstop=None, dt=0.025, v_init=-65.0, record=None, threshold=-20.0):
    """
    Run a current-clamp protocol on the soma.
    steps: list of (start_ms, dur_ms, amp_nA); overlapping steps add.
    record: extra list of (label, segment) to record besides the soma.
    Returns dict(t, v, spikes, extra={label: v}).
    """
    stims = []
    for start, dur, amp in steps:
        s = h.IClamp(cell.soma(0.5))
        s.delay, s.dur, s.amp = start, dur, amp
        stims.append(s)
    cell.attach(*stims)
    t_rec = h.Vector().record(h._ref_t)
    v_rec = h.Vector().record(cell.soma(0.5)._ref_v)
    extra = {lab: h.Vector().record(seg._ref_v) for lab, seg in (record or [])}
    spikes = h.Vector()
    det = cell.spike_detector(threshold)
    det.record(spikes)
    if tstop is None:
        tstop = max(st + d for st, d, _ in steps) + 100 if steps else 1000
    h.dt = dt
    h.finitialize(v_init)
    h.continuerun(tstop)
    return dict(t=t_rec.as_numpy().copy(), v=v_rec.as_numpy().copy(),
                spikes=spikes.as_numpy().copy(),
                extra={k: v.as_numpy().copy() for k, v in extra.items()})


# ----------------------------------------------------------------- features
def rate(spikes, a, b):
    """Firing rate (Hz) between a and b ms."""
    n = np.sum((spikes >= a) & (spikes < b))
    return n / ((b - a) / 1000.0)


def isi_cv(spikes, a, b):
    s = spikes[(spikes >= a) & (spikes < b)]
    if len(s) < 3:
        return np.nan
    isi = np.diff(s)
    return isi.std() / isi.mean()


def spike_width(t, v, spike_t, level=None):
    """Width (ms) of the spike nearest spike_t at half height above -40 mV."""
    i0 = np.searchsorted(t, spike_t - 1.5)
    i1 = np.searchsorted(t, spike_t + 1.5)
    seg_t, seg_v = t[i0:i1], v[i0:i1]
    if not len(seg_v):
        return np.nan
    peak = seg_v.max()
    half = (peak + (-40 if level is None else level)) / 2
    above = seg_t[seg_v > half]
    return above[-1] - above[0] if len(above) else np.nan


def ahp_depth(t, v, spike_t, base):
    """Minimum voltage (mV) in the 50 ms after a spike, relative to base."""
    i0 = np.searchsorted(t, spike_t + 2)
    i1 = np.searchsorted(t, spike_t + 50)
    return v[i0:i1].min() - base if i1 > i0 else np.nan


def mean_v(t, v, a, b):
    m = (t >= a) & (t < b)
    return v[m].mean() if m.any() else np.nan


def min_v(t, v, a, b):
    m = (t >= a) & (t < b)
    return v[m].min() if m.any() else np.nan


def bursts(spikes, max_isi=15.0, min_spikes=3):
    """Group spikes into bursts: >= min_spikes with ISIs <= max_isi."""
    if len(spikes) < min_spikes:
        return []
    out, cur = [], [spikes[0]]
    for s in spikes[1:]:
        if s - cur[-1] <= max_isi:
            cur.append(s)
        else:
            if len(cur) >= min_spikes:
                out.append(cur)
            cur = [s]
    if len(cur) >= min_spikes:
        out.append(cur)
    return out


def in_range(x, lo, hi):
    return (x == x) and lo <= x <= hi   # x == x rejects NaN


def fmt(x, unit=""):
    return "n/a" if x != x else (f"{x:.2f}{unit}" if abs(x) < 10 else f"{x:.1f}{unit}")
