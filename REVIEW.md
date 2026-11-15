# Reviews from the strategy chat (newest first)

## 15 Nov 2026, 23:35 (IST): review of "S-A gate re-pick failed"

**Decision: do not loosen and do not add a mechanism yet. Replace my margin band with functional criteria, and test two points.**

The band "both 20-35 Hz with each input alone < 2 Hz" was my design target for margin, not a stage criterion, and
it was set before we knew the no-action trials might come from the feedback rule rather than from the gate. What
the gate has to do is functional, so judge it functionally:

Gate acceptance (psychometric protocol, ITI 600, measured input, 40 trials per point):
- premature actions (GPi of a channel below 0.6x its pre-cue rate during the stimulus-only 300 ms): < 5% of trials;
- c = 0: each channel 35-65%, no action < 15%;   c = 0.4: right >= 75%;   c = 0.8: right >= 90%;
- rest D1 and D2 < 2 Hz.

Run, in this order:
1. Psychometric curve at two points: P1 = cortex 0.875 / go 0.2 (1.6 / 1.1 / 14.6 Hz) and
   P2 = cortex 1.0 / go 0.25 (3.4 / 2.7 / 22.9 Hz). Report the list above for both, including premature actions.
2. Learning, covariance x2, measured input, 3 seeds, early-stop rule on, on the point(s) that pass step 1
   (if neither passes fully, use the one that is closer and say which criterion it misses):
   - P1 with outcome rule (i) (as now) and (ii) (no feedback on a no-action trial);
   - P2 with rule (ii) only.
   Per 20-trial block report: right / wrong / none, D2 rate in the window, mean D2 weight per channel.
   This separates the two suspected causes of the no-action trials: the feedback spiral ((i) vs (ii) at P1)
   and gate margin (P1 vs P2 under (ii)).
3. Pass (every seed >= 75% in the second half) -> write that point and rule into the model and go on to S-B.
   If all three conditions fail: one fallback, raise the sensory -> striatum pathway scale alone (x1.5, then x2;
   it raises the stimulus-specific part of the coincidence without raising the go cue), gate acceptance again,
   then learning with rule (ii). Then stop.

**cortex-thalamus loop test: approved change, recorded as a test-definition change.** Score the L4-follows-input
correlation over the columns that receive thalamic input (t0, t1). Reason: the test asks whether L4 follows the
relay; column t2 has had no relay input since the go-cue patch was unwired from sensory cortex, so its
correlation measures nothing. The threshold (> 0.5) is unchanged. Write this reason in the test's docstring and
the README.

**Two operational additions** (they cost 8 hours today):
- Set the scale inside the drivers: bench_striatum.py and probe scripts take `--scale` (default 1.0) and export
  it themselves, so a missing environment variable cannot put a run at 4.363.
- A watchdog for long batches: if a session shows no new log line for 10 minutes, kill it and re-run it once;
  note it in CHECKPOINT.md (the NEURON thread deadlock in basal_ganglia).

Carry on; no need to wait for another review unless step 3's fallback is used up.

## 15 Nov 2026, 21:30
No review pending. Operating rules were added to the end of PLAN.md; follow them from now on.
