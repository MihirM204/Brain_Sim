STATUS: CONTINUING S-A (review 23:35: functional gate acceptance at P1 0.875/0.2 and P2 1.0/0.25, then learning)

# Checkpoint log (newest first)

## 15 Nov 2026, 23:55: review applied (operational items, cortex-thalamus test)
- Drivers set the scale themselves: bench_striatum.py, probe_sensory.py, probe_decision.py take --scale (default 1.0)
  and export BRAIN_SCALE before any brain module loads; batch children get --scale too.
- Bench batch watchdog: a session with no new log line for 10 min (gate sessions, which print only at the end: 30 min)
  is killed and re-run once; noted in brain/results/bench/watchdog.log and here.
  (Reason: NEURON thread deadlock in the basal_ganglia region test, 15 Nov, 3.6 h at 0% CPU.)
- Psychometric report: premature actions (GPi < 0.6x pre-stimulus during the stimulus-only period), action 1/2 split.
- cortex-thalamus loop: L4 scored over the thalamus-fed columns (t0, t1), threshold unchanged (approved test-definition
  change). Re-run: PASS, L4 corr 0.57, relay corr 0.98, burst 0.06, contrast 3.71 vs 3.93.

## 15 Nov 2026, 23:25: S-A gate map at scale 1.0 with measured input: no passing point
- brain/results/bench_gatemap_meas.txt. Go alone < 2 only up to go 0.2; cortex alone < 2 only up to ctx 0.875;
  best "both" inside that corner 14.6 Hz (0.875/0.2: 1.6/1.1/14.6). ctx 1.0/go 0.25: 3.4/2.7/22.9.
- 2b point (0.75/0.2) now 1.4/0.3/10.6 Hz (was 16.6 with the old input).
- No listed fallback applies (fallback 1, more margin, needs a passing point first; fallback 2 is for learning).
  The next move would change a criterion or a striatal mechanism -> stop. Psychometric and learning not run.
- Options for review: (a) a band the input can reach (e.g. both >= 15 as on 13 Nov: 0.875/0.2 still fails at 14.6);
  (b) more coincidence gain at fixed single-input rates: e.g. NMDA ratio sweep at go 0.2 (old maps suggest it
  only rescales cortical drive), MSN up-state / threshold, or go cue on NMDA; (c) stronger sensory input
  (the L5 ratio / rates from the probe) so the cortical part of the coincidence is larger.

## 15 Nov 2026, 22:30: gate map ran at the wrong scale; re-running at 1.0
- The gate map with measured sensory input ran at scale 4.363 (BRAIN_SCALE not set; 4.3 h). Not comparable with the
  2b point (scale 1); kept as brain/results/bench_gatemap_meas_scale4.363.txt. At 4.363 no point met the criteria:
  "both" reaches 20 Hz only where go alone >= 1.4 Hz and, at ctx 1.0, cortex alone >= 2.3 Hz.
- Re-running at BRAIN_SCALE=1.0, live feed off. Every run from here sets BRAIN_SCALE=1.0 explicitly.

## 15 Nov 2026, 21:55: t2 -> t2 removed, regression at scale 1.0
- connectome: no go-cue patch (t2) -> sensory column pathway (decision (b), accepted response-window L5 ratio 2.43).
- `run_all.py --scale 1.0 --quick`: 31/31 PASS (basal_ganglia first hung 3.6 h in a NEURON thread deadlock, 0% CPU;
  killed, re-run alone: PASS, 766 s).
- `--only cortex-thalamus`: FAIL, explained by the removal: L4 corr with input 0.50 (needs > 0.5; 0.62 before).
  Per column: t0 0.56, t1 0.48, t2 -0.08 (t2 has no thalamic input now), t0+t1 0.57. Relay unchanged (corr 0.98,
  burst 0.06, contrast 3.71 vs 3.93). Test left as is (scoring only t0+t1 would change what it measures).
  Open question for review: score L4 over the columns that receive thalamic input, or keep as a known FAIL?
- Bench: exact early-stop rule for learning runs (PLAN operating rules), on by default; checked on synthetic outcomes.
