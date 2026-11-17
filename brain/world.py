"""
The world of the behaviour phase: stimuli, a go cue, actions, rewards.

The brain learns a task from experience, so the model is given a world
rather than a program. The world is the sensory input to the sensory
thalamus (two stimulus patterns and a go cue, as 100 generated spike
trains), a readout of what the motor cortex does (which of its two
halves fires at the go cue = action 1 or 2), and a reward that reaches
the brainstem dopamine cells (a burst for a correct action, a dip for a
wrong one), from which the striatum learns (plasticity.py).

    task = Task(n_trials=20, delay=0.0, seed=1)
    trains = task.sensory_trains()              # for Brain(sensory_trains=...)
    ...
    for trial in task.trials:                   # Trial(t0, stimulus, t_stim, t_go, t_resp, t_end)
        b.run(trial.t_resp_end, t_start=True)   # run up to the end of the response window
        action = task.read_action(b, trial)     # 1, 2 or 0 (no response)
        task.reward(b, trial, action)           # dopamine burst or dip
        ...

Trial structure (ms, relative to t0):
    0           stimulus on (A: trains 0-39 at STIM_HZ; B: trains 40-79), for STIM_MS;
                with no delay it stays on through the response
    STIM_MS     stimulus off; delay (no input) for `delay` ms
    t_go        go cue: trains 80-99 at GO_HZ for GO_MS
    t_go..+RESP response window: the action is the motor-cortex half (layer 5)
                with the higher rate, if it exceeds the other by RESP_RATIO
    then        reward, inter-trial interval
"""
import numpy as np
from neuron import h

from brain.regions.base import Region

N_TRAINS = 100
STIM_TRAINS = {"A": range(0, 40), "B": range(40, 80)}
GO_TRAINS = range(80, 100)
BACKGROUND_HZ = 8.0       # stimulus trains between events (the sensory world is never silent)
GO_BACKGROUND_HZ = 0.0    # go-cue trains between cues: the cue is phasic. With 8 Hz background the go-cue
                          # patch of the relay fired ~20 Hz between cues and, through the thalamostriatal
                          # input, drove D1 -> D1 competition all the time, locking in one channel (60-trial
                          # run, 11 Nov 2026: weights learned the mapping, the choice ignored it)
STIM_HZ = 80.0
STIM_MS = 300.0
GO_HZ = 80.0
GO_MS = 400.0           # the go cue lasts through the response window
RESP_MS = 400.0           # response window after the go cue
RESP_RATIO = 1.15         # the winning half must exceed the other by this factor
ITI_MS = 600.0            # inter-trial interval after the response window
REWARD_MS = 300.0
REWARD_AMP = 0.2          # nA onto each dopamine cell at the largest positive prediction error (a phasic burst:
                          # the cells go from ~4 to ~7 Hz). Kept below ~0.2 nA: stronger drive pushes these cells into
                          # depolarisation block (stuck near -30 mV, silent), which ended the first training run
PUNISH_AMP = -0.25        # nA at the largest negative prediction error (a pause in firing: the dip)
MAPPING = {"A": 1, "B": 2}
OUTCOME = {"correct": 1.0, "wrong": -0.5, "none": 0.0}   # r: a wrong action costs something (13 Nov 2026). With
                          # r = 0 for wrong, V(stimulus) fell to ~0 for the stimulus a locked-in channel kept getting
                          # wrong, so those errors gave RPE ~0 and no dip, and nothing pushed the bias out (bench, PLAN step 2)
VALUE_RATE = 0.2          # how fast the expectation of reward follows experience
NONE_FEEDBACK = False     # False: a no-action trial delivers no feedback (no dopamine change, V(stimulus) not
                          # updated). True (r = 0, a dip once V > 0) until 16 Nov 2026; bench, 3 seeds x 120: True
                          # 87/70/68% (FAIL), False 87/79/96% (PASS) (PLAN S-A, README item 19)


class Trial:
    def __init__(self, index, t0, stimulus, delay, iti=None):
        self.index, self.t0, self.stimulus = index, t0, stimulus
        if delay > 0:            # delayed task: the stimulus is gone when the go cue comes
            self.t_stim_off = t0 + STIM_MS
            self.t_go = self.t_stim_off + delay
        else:                    # no delay: the stimulus stays on through the response
            self.t_go = t0 + STIM_MS
            self.t_stim_off = self.t_go + RESP_MS
        self.t_resp_end = self.t_go + RESP_MS
        self.t_end = self.t_resp_end + (ITI_MS if iti is None else iti)
        self.correct = MAPPING[stimulus]
        self.action = None
        self.rates = None

    def __repr__(self):
        return f"Trial {self.index} {self.stimulus}->{self.correct}: action {self.action}"


class Task:
    def __init__(self, n_trials=20, delay=0.0, seed=1, t_first=1000.0, stimuli=None, itis=None):
        """delay: ms between stimulus off and the go cue (0 = no working memory needed).
        stimuli: explicit sequence ('ABBA...'); default alternates pseudo-randomly.
        itis: optional per-trial inter-trial interval (ms), e.g. short settling mini-trials first; default ITI_MS."""
        self.rng = np.random.default_rng(seed)
        self.delay = delay
        if stimuli is None:
            seq = list("AB" * (n_trials // 2 + 1))
            self.rng.shuffle(seq)
            stimuli = "".join(seq[:n_trials])
        self.trials = []
        t = t_first
        for i, s in enumerate(stimuli[:n_trials]):
            tr = Trial(i, t, s, delay, iti=None if itis is None else itis[i])
            self.trials.append(tr)
            t = tr.t_end
        self.tstop = t + 200.0
        self.clamps = []
        self.value = {}           # expected reward per stimulus (the critic)

    # ------------------------------------------------------------ the world
    def rate_fn(self, i):
        """Rate (Hz) of sensory train i as a function of time."""
        events = []
        for tr in self.trials:
            if i in STIM_TRAINS[tr.stimulus]:
                events.append((tr.t0, tr.t_stim_off, STIM_HZ))
            if i in GO_TRAINS:
                events.append((tr.t_go, tr.t_go + GO_MS, GO_HZ))

        def fn(t):
            for a, b, r in events:
                if a <= t < b:
                    return r
            return rest
        rest = GO_BACKGROUND_HZ if i in GO_TRAINS else BACKGROUND_HZ
        return fn

    @staticmethod
    def sensory_groups():
        """The topographic map: stimulus A, stimulus B and the go cue each
        excite their own patch of the sensory relay (a third each)."""
        return [list(STIM_TRAINS["A"]), list(STIM_TRAINS["B"]), list(GO_TRAINS)]

    def sensory_trains(self):
        return [Region.modulated_times(self.rng, self.rate_fn(i), 0, self.tstop) for i in range(N_TRAINS)]

    # ------------------------------------------------------------ readout
    @staticmethod
    def motor_halves(b, side="L"):
        l5 = b.region(side, "motor_cortex").pops["l5"]
        return l5, np.array_split(np.arange(l5.n), 2)

    def read_action(self, b, trial, side="L"):
        l5, (h0, h1) = self.motor_halves(b, side)
        r = l5.rates(trial.t_go, trial.t_resp_end)
        r0, r1 = float(r[h0].mean()), float(r[h1].mean())
        base = l5.rates(trial.t_go - 300.0, trial.t_go)
        b0, b1 = float(base[h0].mean()), float(base[h1].mean())
        trial.rates = (r0, r1, b0, b1)
        # the action is the motor representation that wins during the response:
        # one half must out-fire the other by RESP_RATIO. The two halves share slow
        # swings of the whole area (both up or both down over a second), which a
        # reader of their difference does not see; the earlier rise-above-own-
        # baseline rule turned every down-swing into "no action"
        if r0 >= RESP_RATIO * max(r1, 1e-3):
            trial.action = 1
        elif r1 >= RESP_RATIO * max(r0, 1e-3):
            trial.action = 2
        else:
            trial.action = 0
        return trial.action

    def choice_trace(self, b, trial, side="L"):
        """Where the choice stands at each stage during the response: striatal D1
        of the two motor channels, their GPi output, and the two motor relay
        halves (diagnostic for the trial line)."""
        bg = b.region(side, "basal_ganglia")
        d1 = bg.pops["msn_d1"].rates(trial.t_go, trial.t_resp_end)
        gpi = bg.pops["gpi"].rates(trial.t_go, trial.t_resp_end)
        ch = bg.channels
        rel = b.region(side, "thalamus").pops["motor_relay"]
        rr = rel.rates(trial.t_go, trial.t_resp_end)
        h = np.array_split(np.arange(rel.n), 2)
        return (float(d1[ch[0]["msn_d1"]].mean()), float(d1[ch[2]["msn_d1"]].mean()),
                float(gpi[ch[0]["gpi"]].mean()), float(gpi[ch[2]["gpi"]].mean()),
                float(rr[h[0]].mean()), float(rr[h[1]].mean()))

    def nonmotor_trace(self, b, trial, side="L"):
        """The third striatal channel (channel 1 of the code: the non-motor, prefrontal / association loop): its
        D1 rate and GPi rate in the response window and its D1 rate at rest (300 ms before the stimulus). It is not
        an action, but it competes in the striatum, so every decision readout prints it (review 17 Nov 2026, 18:20)."""
        bg = b.region(side, "basal_ganglia")
        c1 = bg.channels[1]
        d1w = float(bg.pops["msn_d1"].rates(trial.t_go, trial.t_resp_end)[c1["msn_d1"]].mean())
        gw = float(bg.pops["gpi"].rates(trial.t_go, trial.t_resp_end)[c1["gpi"]].mean())
        d1r = float(bg.pops["msn_d1"].rates(trial.t0 - 300.0, trial.t0)[c1["msn_d1"]].mean())
        return d1w, gw, d1r

    # ------------------------------------------------------------ reward
    def attach(self, b):
        """One current clamp per dopamine cell, re-aimed at each outcome (made
        once at build time, since adding point processes mid-run is costly)."""
        bs = b.region("M", "brainstem")
        self.clamps = []
        for c in bs.pops["dopamine"].cells:
            ic = h.IClamp(c.soma(0.5))
            ic.delay, ic.dur, ic.amp = 0, 0, 0
            c.attach(ic)
            self.clamps.append(ic)

    def reward(self, b, trial, action):
        """Deliver the outcome to the dopamine cells as a reward prediction
        error: dopamine neurons fire for reward that is better than expected
        and pause for reward that is worse (Schultz 1997). The expectation is
        a running estimate of how often this stimulus has been rewarded (in
        the brain it reaches the dopamine cells from the striatum and the
        VTA's GABA cells; here it is computed directly). So early on a correct
        choice brings a full burst, and once the task is learned the burst
        shrinks while an error brings a deep pause."""
        if not self.clamps:
            self.attach(b)
        if action == 0 and not NONE_FEEDBACK:
            # no action, no outcome: the dopamine cells get nothing and the expectation is
            # left as it was (with r = 0 and V > 0 a no-action trial would bring a dip)
            for ic in self.clamps:
                ic.delay, ic.dur, ic.amp = trial.t_resp_end, REWARD_MS, 0.0
            trial.outcome, trial.rpe = 0.0, 0.0
            return 0.0
        r = OUTCOME["none" if action == 0 else "correct" if action == trial.correct else "wrong"]
        v = self.value.get(trial.stimulus, 0.0)     # a naive animal expects nothing
        rpe = r - v
        self.value[trial.stimulus] = v + VALUE_RATE * rpe
        amp = (REWARD_AMP if rpe > 0 else PUNISH_AMP) * min(1.0, abs(rpe) / 0.5)   # full burst or dip from |rpe| 0.5, never above the caps
        for ic in self.clamps:
            ic.delay, ic.dur, ic.amp = trial.t_resp_end, REWARD_MS, amp
        trial.outcome, trial.rpe = amp, rpe
        return amp

    # ------------------------------------------------------------ scoring
    @staticmethod
    def run_verdict(hits, n_plan=120):
        """The learning-run decision after each trial (PLAN: operating rules 15 Nov and "Learning-run length",
        16 Nov 2026). hits: one bool per trial done (correct or not). Returns (state, note), state None (go on),
        "pass80", "pass120" or "fail"; a set state means the outcome is certain and the run may stop there.
        - Pass at 80: trials 41-80 hold >= 30 correct and more than trials 1-40; certain from trial 60 on.
        - Otherwise the original rule: trials 61-120 >= 45 correct and more than trials 1-60, exact early stop,
          never a stop before trial 80 (the 80-trial chance is open until then).
        Only defined for 120-trial runs (None otherwise)."""
        n = len(hits)
        if n_plan != 120:
            return None, None
        c40 = sum(hits[:40])
        if 60 <= n <= 80:
            c = sum(hits[40:n])
            if c >= max(30, c40 + 1):
                return "pass80", f"passed at trial {n} by the 80-trial criterion ({c} correct of trials 41-{n}; trials 1-40: {c40})"
        if n < 80:
            return None, None
        c1, c2, left = sum(hits[:60]), sum(hits[60:n]), n_plan - n
        if c2 >= max(45, c1 + 1):
            return "pass120", f"passed at trial {n} by the 120-trial criterion ({c2} correct of trials 61-{n}; trials 1-60: {c1})"
        if c2 + left < 45 or c2 + left <= c1:
            return "fail", (f"fail certain at trial {n} (80-trial chance missed: {sum(hits[40:80])} correct of trials 41-80, "
                            f"trials 1-40 {c40}; {c2} correct of trials 61-{n}, trials 1-60 {c1})")
        return None, None

    def score(self, trials=None):
        trials = trials or self.trials
        done = [t for t in trials if t.action is not None]
        correct = sum(1 for t in done if t.action == t.correct)
        acted = sum(1 for t in done if t.action != 0)
        return dict(n=len(done), correct=correct, acted=acted,
                    pct=100.0 * correct / max(len(done), 1), pct_of_acted=100.0 * correct / max(acted, 1))
