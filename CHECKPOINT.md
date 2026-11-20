STATUS: FROZEN at v1.0. Owner to push and publish (entry 23:05); work continues in ~/Documents/GitHub/brain-sim-v2

**This repository is frozen at v1.0. Version 2 is developed in `brain-sim-v2`.**

# Checkpoint log (newest first)

## 20 Nov 2026, 23:05: A4-A5: commit "Version 1.0: final" (92f8203), annotated tag v1.0; NOT pushed: owner action needed
- Push failed: no GitHub credentials on this Mac for Claude Code (https remote, keychain has none) and `gh` is not installed.
- **What the owner must do (once):**
  1. In a terminal: `cd ~/Documents/GitHub/brain-sim && git push origin main && git push origin v1-18nov v1.0`
     (GitHub asks for your username and a personal access token as the password). Do NOT push `fix-onesided` or `realism`.
  2. In the browser: https://github.com/MihirM204/brain-sim/releases/new : "Choose a tag" -> v1.0; title
     "brain-sim Version 1.0"; paste the whole of RELEASE_NOTES_v1.0.md into the description; "Publish release".
     Visibility, archive and licence unchanged.
- **A5: this is the last commit on this repository's main. Nothing else is ever committed here; Version 2 lives in
  `brain-sim-v2`.**

## 20 Nov 2026, 22:56: A1-A3 (review 17:00): Version 1.0 finalised; viewer checked; viewer left running
- A1: README top section "Version 1.0 (final, 20 Nov 2026)" (verdict table, limitations, how to run, viewer, frozen line);
  frozen line also at the top of CLAUDE.md, PLAN.md, this file. No model file changed (diff to v1-18nov over the model empty).
- A2: viewer works (brain/results/viewer_check_v1.txt): thalamus region test (2096 cells) and a 2-trial full one-sided
  run (5794 cells, 2 of 2 correct): /, /anatomy.js, /live/meta.json, /live/frames.json all 200; meta cell counts match;
  frames.json t1 advances (920 -> 1060, 1040 -> 1100 ms over 5 s); title "brain-sim live"; no feed-off lines. No fix needed.
- **Viewer server LEFT RUNNING at http://127.0.0.1:8765 (python brain/live_view.py --no-open), with a loop re-running
  `run_region.py thalamus` from 22:56 to about 23:30 IST** (brain/results/viewer_check/loop30.sh, log loop30.log).
- A3: replay/sd_learned (4.4 MB) kept; .gitignore adds caches and viewer-check logs; RELEASE_NOTES_v1.0.md written.

## 20 Nov 2026, 14:55: dev lane (R0, the remaining cell types): no machine-readable source reachable
- The scorecard covers the 6 cortical types (Allen Cell Types tables). For the other 16 (MSN, relay, reticular, Purkinje, deep
  nuclei, granule, Golgi, CA1, CA3, dentate, pallidal, STN, modulator, ...) Allen has no data; NeuroElectro's API
  (neuroelectro.org/api) no longer answers (the domain serves a GitHub Pages 404). Rows from papers need each source opened and
  the number found (targets.py rule 3): slow, manual work I have not started; waiting for a choice of source.

## 20 Nov 2026, 14:50: N13 done (diag/N13_cerebellum.txt): no change works; phase-2 findings written into README
- Deep nuclei pairwise r: base 0.43 / 0.37; k1 0.47 / 0.38 (pontine 0.06 / 0.11: the cortex input is now asynchronous);
  k1+c1 0.30 / 0.36; k1+c2 0.45 / 0.40; k1+c3 0.33 / 0.35 (mediodorsal relay out of range); k1+c4 0.31 / 0.44. Motor relay
  0.23-0.54 throughout. Golgi (20 cells) r 0.5-0.7 in every run: the likeliest generator, not tested.
- README: new section "After Version 1: what the diagnosis found" (findings with numbers, the probe table, Version 2's
  requirements). No model change on main; fix-onesided unmerged. No further read-out probes.

## 20 Nov 2026, 14:40: review 14:35: the read-out chase on Version 1 ends after N13
- No further read-out probes. Stage 5 on Version 1 stays 2 of 3 seeds. README gets "After Version 1: what the diagnosis found"
  (drafted; N13's line added when it ends). fix-onesided stays unmerged. Heavy lane idle after N13 until the owner decides on
  Version 2; dev lane: R0 scorecard for the remaining cell types (measurement only). Version 2 plan: PLAN.md (reviewer), not started.

## 20 Nov 2026, 13:45: step 1 (review 12:15): naive-weight probes, scale 1.0, brain seed 3, 32 trials, dt 0.05
| | baseline | k1 (surround 4 in assoc / PFC / motor) |
| ratio / SD of log / distance | 1.40 / 0.14 / 1.35 SD | 1.37 / 0.17 / 1.04 SD |
| under 1.15 (no action) | 9% (2) | 22% (6) |
| relay winner / other (acted, means) | 4.91 / 2.21 | 5.04 / 2.20 |
| motor L5 winner / other (acted) | 7.55 / 5.32 | 4.20 / 2.89 |
| L5 floor (rest motor L5) | 7.25 | 3.81 |
| premature | 0 | 0 |
| rest splits | 7/32 (22%) | 14/32 (44%) |
| wrong (striatal / read-out) | 15 (15 / 0) | 13 (13 / 0) |
| striatal winners (D1 >= 15 Hz and >= 2x) | 31/32 | 25/32 (winner D1 21.7 -> 17.2 Hz) |
| rest D1 / D2 | 3.36 / 3.75 | 0.71 / 0.61 |
| range | all in | all in |
- k1 halves the L5 floor (7.25 -> 3.81) but the winner's rise halves with it (2.2 -> 1.3 Hz): the ratio does not rise (1.40 -> 1.37)
  and the spread rises (0.14 -> 0.17), rest splits double. Source 1 alone does not help the read-out at naive weights. Note the
  naive baseline's spread is already 0.14 (learned weights, N3: 0.20). Wrong actions are naive-striatum errors (no learning).

## 20 Nov 2026, 12:20: review 12:15 applied
- probe_decision --surround3 G (g_surround G in association / prefrontal / motor). Step 1 started 12:05: naive-weight probes
  (scale 1.0, brain seed 3, 32 trials, dt 0.05, 5 threads each) baseline and --surround3 4.0 (brain/batches/k1_probes.sh).
- N13 prepared and queued (brain/batches/n13.sh, starts when both probes end): base and k1 with the cerebellar populations
  (granule, Golgi, Purkinje, deep nuclei, pontine), then k1 + c1 / c2 / c3 / c4, seeds 3 and 1 at 5 threads; n13_table.py.
- Cerebellum at scale 1: 1000 granule, 20 Golgi, 24 Purkinje, 16 deep cells, 200 basket; 48 pontine cells; each deep cell hears 8
  Purkinje cells (overlap between two deep cells ~ 8 / 24 = 1/3); mossy fan-in 4 per granule cell, 8 per deep cell.
- c1 as asked is impossible (40 Purkinje inputs per deep cell > 24 Purkinje cells). The review's fallback, the fan-in that keeps
  the overlap under a quarter, is k 5 (5 / 24 = 0.21), weight x 8/5 (same mean): FEWER inputs than now, so c1 here tests less
  averaging, not more; said in the table. c2 = pontine x4 (192), mossy fan-in per granule cell unchanged; c3 = deep x4 (64).
  Smoke (k1 + c4, 0.7 s): builds; cerebellar basket out of range in the first 0.7 s (to be seen over 4.5 s).

## 20 Nov 2026, 11:10: N12 done (diag/N12_async.txt): no knob works alone
- Motor-loop pair r (mean of motor L2/3, L5, relay over seeds 3 and 1): base 0.31; k1 surround 4: 0.22; k4 thalamic loops x0.5: 0.23;
  k3 cortex -> cortex x0.5: 0.35; k6 L2/3 recurrence x0.5: 0.41; k5 noise rate x2 / w x0.5: 0.40; k2 basket x1.5: 0.42. All in range.
- k1 desynchronises association and prefrontal cortex (L2/3 r 0.08 / 0.06, L5 ~0; L2/3 at 4.3 / 3.5 Hz) and motor L5 nearly
  (0.07 / 0.13), not motor L2/3 (0.23), the motor relay (0.32) or the deep nuclei (0.43). The relay and deep nuclei stay correlated
  under every knob (N9's cerebellar path). Per the rule: report k1 and k4; nothing combined; the naive probes not run.

## 20 Nov 2026, 10:10: review 10:00 applied: scale-2 naive probe stopped (at ~1 h of ~2); N12 started
- n11_scale.py --knob (run options): k1 g_surround 4.0 in association / prefrontal / motor (AREA_OPTS gives sensory cortex g_col 8
  and g_surround 4; g_col 8 NOT added); k2 every basket -> pyramids NetCon x1.5 in the three areas (the motor own-channel basket
  -> L5 left as is); k3 every cortex-cortex pathway x0.5 (feedforward and feedback, all areas); k4 mediodorsal -> prefrontal /
  association and motor relay -> motor cortex x0.5; k5 the three areas' pyramid noise E and noise I: rate x2, weight x0.5; k6 the
  three areas' L2/3 -> L2/3 x0.5. Added populations: association L2/3, every L5, mediodorsal relay.
- brain/batches/n12.sh: base + k1-k6, seeds 3 and 1 side by side at 5 threads (~10 min a pair, ~75 min); n12_table.py writes
  N12_async.txt with means over the seeds and the fixed reading (pair r <= 0.10 on both seeds in motor L5, L2/3 and relay).
- probe_decision has none of these knobs yet: if one works, I add it as a probe option for the naive probes with / without it.

## 20 Nov 2026, 08:50: N11 (diag/N11_scale.txt)
- Motor relay absolute CV400, seed 3: scale 1 0.368, 2 0.547, 4 0.211 (4 / 1 = 0.57); seed 1: 0.256 (1), 0.290 (2). Motor L5: 0.209,
  0.336, 0.158 (0.76); seed 1 0.157, 0.165. Pairwise 50 ms correlations in the motor loop stay at 0.25-0.38 at every scale;
  CV / counting rises with scale. All populations in range at scales 2 and 4 (23,176 cells at 4: 23 min for 4.5 s at 10 threads).
- Fixed rule: relay <= 0.65, L5 between -> run the 32-trial naive read-out probe at scale 2.0 only and report: started 08:48
  (probe_decision --scale 2.0, brain seed 3, no checkpoint, 10 threads).
- My reading beside the rule: the evidence leans to dynamics (correlations do not fall with size; the seed scatter at one scale is
  as large as the scale effect), not to finite size.

## 20 Nov 2026, 08:05: review 07:50 applied: N11 started
- run_brain._sync: the sleep test now prints the cortex synchrony / its counting value beside the raw CV (reporting only; the
  criterion is unchanged).
- n11_scale.py: the one-sided brain as run_task builds it, at rest (task background input, no trial), learning off, dt 0.05, 4.5 s,
  measured 0.5-4.5 s; per population (motor relay, L5, L2/3, prefrontal L2/3, deep nuclei, pontine, GPi, sensory L2/3): cells,
  rate, absolute CV400 and CV50 with / counting, mean pairwise 50 ms count correlation (200 pairs of active cells), range check.
  Smoke (scale 1, 0.9 s, 8 threads): 84 s, range OK. brain/batches/n11.sh: scale 1 (seeds 3, 1) and 2 (seeds 3, 1) side by side
  at 5 threads, then scale 4 (seed 3) at 10; n11_table.py -> N11_scale.txt with the reading (CV400 scale 4 / scale 1, seed 3).

## 20 Nov 2026, 06:25: N10 step 2 (diag/N10_synchrony.txt): the volleys are already at 01328b2 -> stopped
- Motor relay CV400 / counting: 01328b2 6.4x, HEAD 6.2x; motor L5 5.7x / 7.1x; motor L2/3 5.6x / 6.0x. Not asynchronous at 01328b2.
- run_brain's "cortex synchrony" (sensory L2/3 10 ms CV, not normalised) 0.66 -> 1.30 is a RATE effect: sensory L2/3 11.4 -> 3.0 Hz
  (f7dbfa9's surround x4 the likely cause), CV / count 2.1-2.5 at both. It does not measure the motor volleys.
- At both commits the excess rises along the chain: sensory ~2x, association 3-5x, prefrontal 4-6x, motor ~6x (L2/3, L5, relay).
- Caveat: 01328b2 ignores BRAIN_DT (ran at 0.025). f7dbfa9 / 553de16 / fe98935 not run (review: stop and think again).

## 20 Nov 2026, 05:55: review 06:00: N10 (when did the cortex start firing in volleys?)
- Step 1: run_brain's "cortex synchrony" (t_sleep, the waking half) = the CV of the SENSORY cortex L2/3 population count in 10 ms
  bins over 500-2000 ms, mean of the two sides (_sync, run_brain.py). One area, one layer; not divided by its counting value, so a
  lower L2/3 rate alone raises it (sensory L2/3 has 240 cells: counting CV 0.20 at 10 Hz, 0.32 at 4 Hz). N10's table gives each
  CV with its counting value.
- n10_state.py (self-contained, runs in a worktree at any commit): two-sided brain, 4 s, no stimulus, dt 0.05; per population rate,
  CV at 50 ms and 400 ms with counting values; JSON per commit; n10_table.py writes N10_synchrony.txt.
- Bisect worktrees reset (their old local edits from the N1 bisect discarded): brain-sim-bisect at 01328b2, brain-sim-bisect2 at
  f7dbfa9. The .mod files are the same at all four commits and HEAD. Running 01328b2 and HEAD now.

## 20 Nov 2026, 05:40: N9b seed replicates (diag/N9_volleys.txt, last section)
- Mean relay CV400 over seeds 1-3: base 0.39 (0.37 / 0.30 / 0.50); m2 0.35 (inside the scatter: seed 1's 0.26 was luck); m3 0.30
  (0.30 / 0.28 / 0.31; deep sync 1.7-1.8 on every seed vs 2.5); m2 + m3 at a matched relay rate (f 1.09: 6.2-7.5 Hz) 0.25
  (0.19 / 0.28 / 0.27; deep sync 1.7-1.8; relay-L5 r 0.80-0.88). The first run of m2 + m3 (f 1.29) had the relay at 10-10.5 Hz
  (0.20, not comparable: my compensation was taken from m3 alone).
- So: no single change reaches 0.23; m2 + m3 is at the line on the mean (one of three seeds under it) and removes ~60% of the excess
  variance. In my judgement the closer-to-real change is m3's direction (the Purkinje cells share too much drive: 48 pontine
  cells feed the whole granule layer; real cerebellar cortex gets many independent mossy inputs), not cutting the mossy path:
  the real fix would be more, independent mossy sources (or granule input that decorrelates them), keeping the cerebellum's
  function. m2 (weaker Purkinje inhibition) is a gain change, not a decorrelation. Deep nuclei here fire at ~25 Hz only when
  driven (deep noise x3 changed nothing).

## 20 Nov 2026, 05:05: N9b (one change at a time, relay held at 6-8 Hz; single seed 1; base CV400 scatter across seeds 0.30-0.37)
| cond | f | deep Hz | deep sync | relay | CV50 | CV400 | r rel-L5 | pontine sync | Purkinje Hz |
| base | 1.00 | 25.5 | 2.52 | 6.96 | 0.87 | 0.37 | 0.87 | 2.98 | 44.2 |
| m1 mossy -> deep off | 1.00 | 26.6 | 2.66 | 6.70 | 0.93 | 0.46 | 0.84 | 3.00 | 43.7 |
| m2 Purkinje -> deep x0.5 | 1.00 | 29.6 | 2.14 | 7.16 | 0.83 | 0.26 | 0.84 | 2.65 | 44.4 |
| m3 mossy -> granule off | 1.29 | 24.0 | 1.70 | 7.17 | 0.72 | 0.30 | 0.79 | 2.54 | 36.9 |
| m4 deep -> relay k 8, w/2 | 1.00 | 26.0 | 2.47 | 7.13 | 0.92 | 0.30 | 0.84 | 3.05 | 44.7 |
| m5 deep noise x3 | 1.08 | 25.4 | 2.41 | 7.05 | 0.93 | 0.29 | 0.88 | 2.93 | 44.6 |
| m6 deep -> relay delay 2-8 | 1.10 | 25.5 | 2.45 | 7.51 | 0.91 | 0.31 | 0.87 | 3.05 | 43.9 |
- No change reaches CV400 <= 0.23 on seed 1; m4-m6 (relay-side averaging, deep noise, delays) leave the deep synchrony at 2.4-2.5 and
  their CV400 (0.29-0.31) is inside the base's seed scatter. The synchrony does not come straight from the pontine volleys (m1: 2.66);
  it comes through the cerebellar cortex: cutting mossy -> granule (m3) drops it most (1.70; Purkinje 44 -> 37 Hz), and halving the
  Purkinje inhibition (m2) lowers it (2.14) with the best relay CV400 (0.26). The deep cells are paced by Purkinje cells pausing together.
- Structure behind it: 16 deep cells, ~8 Purkinje inputs each, 48 pontine cells feeding the granule layer: few, shared inputs.
- Replicates running (light lane, cores free): base seed 3; m2, m3 seeds 2-3; m2 + m3 seeds 1-3 (m3 rows with f 1.29).

## 20 Nov 2026, 04:45: P3 (deep nuclei -> motor relay x0.5; seed-3 end weights, brain seed 3, 32 trials, dt 0.05, 8 threads): FAIL
- Relay rest 0.89 Hz (bound 3-6; baseline 4.7): OUT. Response window relay winner / other 0.78 / 0.04 (acted), motor L5 4.49 / 3.84.
- Ratio 1.05, SD of log 0.15 (the spread line 0.14 is nearly met, but only because there is almost no signal), distance -0.57 SD;
  no action 21/32; motor follows 9/11; rest splits 12/32 (38%); wrong 2 (read-out 2, striatal 0); premature 0; rest D1 1.29, D2 0.91.
- As expected in the 01:45 / 04:00 reviews: halving the cerebellar drive takes away the relay's level with its noise (the relay
  needs the deep-nuclear drive to fire at all). The level-preserving versions are N9b's (running).

## 20 Nov 2026, 04:25: B bench done (diag/B_bench.txt; floor tuned to 4.5 +- 0.3 Hz where reachable, 32 trials)
| cond | floor | ratio | SD | dist | rest splits | E / I rest (uS*Hz) | I/E |
| B0 default | 4.47 | 1.24 | 0.12 | 0.59 | 28% | 0.59 / 2.48 | 4.2 |
| B1 basket x0.5 | 4.44 | 1.34 | 0.09 | 1.73 | 9% | 0.41 / 1.51 | 3.7 |
| B2 L5 leak x0.33 | 6.54 (not reached) | 1.18 | 0.07 | 0.39 | 9% | 0.12 / 2.54 | 20.8 |
| B3 B1+B2 | 7.45 (not reached) | 1.18 | 0.06 | 0.38 | 0% | 0.13 / 1.59 | 11.9 |
| B4 relay -> cortex 4 | 4.58 | 1.68 | 0.13 | 2.83 | 16% | 0.50 / 2.64 | 5.3 |
| B5 W/L 12/2 | 4.41 | 1.64 | 0.13 | 2.75 | 16% | 0.59 / 2.47 | 4.2 |
| B5 W/L 20/2 | 4.42 | 2.19 | 0.12 | 5.21 | 28% | 0.59 / 2.47 | 4.2 |
- Shunt / leak hypothesis (ratio >= 1.5 in B2 or B3 would support it): NOT supported in the bench, but not cleanly tested: with a third
  of the leak, L5 fires at 6.5-7.5 Hz with almost no background (bg 0.02: the cells fire by themselves), so the floor cannot be
  matched; at that floor the ratio is 1.18. Halving basket inhibition at a matched floor raises the ratio a little (1.24 -> 1.34).
- Relay contrast is the lever in the bench: doubling the relay -> cortex weight (1.68) or a relay message of 12 / 2 (1.64) clears 1.6;
  the default cortex needs about twice the relay contrast it gets in the brain (5.5 / 1.9) to reach the 2.2 SD line at the bench's
  spread (0.12-0.13, the counting floor: the bench has no volleys).
- N9b so far: base deep sync 2.52 (pontine 2.98); m6 (delays 2-8 ms) relay 5.57 -> CV400 0.24, being re-run at f 1.105 for the rate.

## 20 Nov 2026, 04:05: review 04:00 applied: N9b started
- The cerebellum in the assembly: 16 deep-nuclear cells (each relay cell takes k = 4 of them: every deep cell reaches ~30 of the 120
  relay cells), driven by 48 pontine cells through the mossy collaterals, inhibited by Purkinje cells, each with one 20 Hz noise train.
- n9_volleys.py: --pathway (k / scale / delay range of a connectome pathway before the build), --stim-rate (NetStim rate by label),
  per-input synchrony (CV of the population count in 5 ms bins / counting value) and rate, Purkinje added. n9b.py runs base, m1
  mossy -> deep off, m2 Purkinje -> deep x0.5, m3 mossy -> granule off, m4 deep -> relay k 8 at half weight, m5 deep noise rate x3,
  m6 deep -> relay delay 2-8 ms; relay kept within 6-8 Hz by rescaling deep -> relay (up to 3 tries, reported); jobs start only when
  the cores allow (probe = 8). Table appended to N9_volleys.txt. Heavy lane: nothing after P3 unasked.

## 20 Nov 2026, 03:30: N9 result: the volleys reach the relay mainly through the cerebellar input, by synchrony
- Base input rates: GPi 56.9 Hz, deep nuclei 25.5, pontine 6.2, reticular 16.1. Poisson deep input at 35 / 50 Hz: relay 3.35 / 7.55 Hz
  (the real input at 25.5 Hz drives the relay as hard as Poisson at ~48 Hz: its spikes come together). At the matched relay rate
  (50 Hz: relay 7.55 vs 6.96) relay CV400 0.37 -> 0.23 (count 0.05), CV50 0.87 -> 0.60, relay-L5 r 0.87 -> 0.64: about 63% of the
  excess variance (CV^2 - count^2) removed. Both inputs Poisson (GPi 59, deep 50): relay 3.94, CV400 0.19 (0.07): ~77% removed.
  The rest is the relay's own loop with cortex (the relay -> cortex cut leaves 0.24).
- The deep-nuclear input is common to both relay halves (+0.31 / +0.31 in the brain): it carries level and common noise, no
  choice. The link N9 names: deep nuclei -> motor relay. Whole-brain probe P3 started (review 01:45: ONE probe of the named link):
  --cb-relay 0.5, N3 setting otherwise (seed-3 end weights, brain seed 3, 32 trials, dt 0.05, 8 threads); judged on the spread
  (SD of log <= 0.14 with the ratio >= 1.38). Expect a lower relay rest rate (3-6 Hz bound; baseline 4.7): report, not fixed.

## 20 Nov 2026, 03:15: N9 link conditions and the first input swap (table: diag/N9_volleys.txt)
- Base relay CV over 400 ms 0.37 / 0.30 (seeds 1 / 2; counting 0.05-0.06). One link at a time: (a) reticular -> motor relay x0.25
  0.36; (b) L6 -> reticular 0 0.46; (c) L6 -> relay 0 0.52; (d) relay -> motor cortex x0.5 0.26, 0 0.24 (the relay keeps its
  volleys, CV50 0.99, and the relay-L5 r goes 0.87 -> -0.02); (e) relay -> reticular 0 0.27; (f) arousal 1.1 0.33; (g) L5 recurrence
  x0.5 0.43; (h) same-side callosal 0 0.29. None brings it near counting: the generator is not in the relay - reticular - motor
  cortex loop; the volleys reach the relay through its inputs (they appeared in the calibration only with the real pallidum and
  cerebellum).
- Input swap (real pathway 0, Poisson trains at the brain rate in its place): GPi -> Poisson: relay 4.4 Hz, CV400 0.34 (count 0.07):
  NOT the pallidum. Deep nuclei -> Poisson 24.4 Hz: relay 1.5, 0.27 (0.12), r 0.73; both: 0.7, 0.24 (0.17). Inputs in the base: GPi
  CV400 0.08, r with relay -0.06; deep nuclei 0.11, r 0.47; pontine 0.17, r 0.58. The cerebellar path (motor L5 -> pontine -> mossy ->
  deep nuclei -> relay) is the candidate, but the swap at 24.4 Hz cut the relay rate 7.0 -> 1.5: rerunning with the input rates
  printed and the Poisson deep input at 35 and 50 Hz to match the rate before judging.

## 20 Nov 2026, 02:30: N9 calibration reached with thalamus + motor_cortex + basal_ganglia + brainstem + cerebellum
| assembly (6 s, dt 0.05, seed 1) | relay | L5 | reticular | relay CV 50 ms (count) | CV 400 ms (count) | relay-L5 r | peak |
| brain (review 01:45) | 4.6 | 6.5 | 14.8 | 1.13 | 0.34 | 0.9 | 4-10 Hz band |
| thal + motor ctx, generated GPi / deep | 0.44 | 4.1 | 12.9 | 1.00 (0.62) | 0.41 (0.22) | 0.29 | 7 |
| + basal ganglia | 1.27 | 4.7 | 11.5 | 0.92 (0.36) | 0.29 (0.13) | 0.60 | 22 |
| + BG + brainstem | 1.67 | 4.7 | 11.9 | 0.93 (0.32) | 0.43 (0.11) | 0.76 | 28 |
| + BG + brainstem + cerebellum (N9 base) | 6.96 | 8.8 | 16.1 | 0.87 (0.15) | 0.37 (0.05) | 0.87 | 31 |
| + the same + prefrontal | 6.23 | 8.0 | 17.4 | 0.90 (0.16) | 0.30 (0.06) | 0.79 | 15 |
The volley statistics (400 ms CV 7x counting, relay-L5 r 0.87) are reproduced once the real pallidum and cerebellum are in; rates
are about 50% above the brain's. Base = the cerebellum row. Conditions (brain/batches/n9.sh): seed-2 base (scatter), (a) reticular ->
motor relay x0.25 (A and B), (b) motor L6 -> reticular 0, (c) motor L6 -> motor relay 0, (d) relay -> motor cortex scale 1.0 (x0.5)
and 0, (e) motor relay -> reticular 0, (f) arousal 1.1 (waking brain: 1.00; 1.35 runs away), (g) l23 -> l5 and l5 -> l5 x0.5,
(h, added) the same-side callosal loop 0.

## 20 Nov 2026, 01:55: review 01:45: acetylcholine FAIL final; P1 closed; N9 (which link makes the volleys) started
- n9_volleys.py: thalamus + motor_cortex, one side (same-side callosal loop included, as the recorded brain on main), GPi and
  deep-nuclei inputs to the motor relay generated at 59 / 24.4 Hz, prefrontal feedforward at 0.25 x 13.5 Hz; run options scale
  NetCons by label / pre / post; prints relay and L5 rates, relay CV (50 ms, 400 ms) with counting values, relay - L5 correlation,
  spectral peak. 6 s at dt 0.05, ~6 min at 2 threads.
- Calibration 1 (that assembly): relay 0.44 Hz (brain 4.6), L5 4.1 (6.5), reticular 12.9 (14.8); relay CV 1.00 at 50 ms (count
  0.62), 0.41 at 400 ms (count 0.22); relay - L5 r 0.29 (brain 0.9); peak 7.1 Hz. Does not reproduce: the relay is almost silent.
  Variants (the first launch passed no options, a zsh word-splitting slip; re-run): + brainstem: relay 0.46 Hz, r 0.37 (no change;
  the brain's waking arousal is mean(NA 4.03/4.0, ACh 4.42/4.5) = 1.00, the build default); arousal 1.35: runaway (relay 225 Hz,
  reticular 281 Hz): the relay is very steep in arousal between 1.0 and 1.35; GPi 40 Hz: relay 1.9 Hz, L5 4.5, CV 0.61 / 0.17,
  r 0.48, peak 23 Hz.
- The brain's drive onto the motor relay (N3 base table, rest of acted trials, loser half): GPi -0.42, deep nuclei +0.31, L6 +0.07,
  reticular -0.16 uS*Hz; the assembly's is about -0.35 / +0.29 / +0.05 / -0.06: LESS net inhibition, yet the relay fires 10x less.
  So the mean drive is not what differs; the timing is a candidate (the brain's GPi is irregular, CV 0.63, with pauses that let
  the relay rebound; the stand-in is Poisson). Next: the real basal ganglia in the assembly (+BG, +BG + brainstem), running.

## 20 Nov 2026, 00:30: P1 (GPi -> motor relay x2 + deep nuclei -> motor relay x2; seed-3 end weights, brain seed 3, 32 trials, dt 0.05, 8 threads)
| | baseline (N3, 2.0) | P1 |
| geo-mean ratio / SD log / distance | 1.41 / 0.20 / 1.00 SD | 1.53 / 0.28 / 1.03 SD |
| under 1.15 (no action) | 22% (6) | 16% (5) |
| relay winner / other median (acted means) | 4.9 / 1.6 | 15.5 / 5.8 (14.3 / 5.2) |
| motor L5 winner / other median | 7.0 / 5.1 | 11.6 / 7.6 |
| relay rest rate (must stay 3-6 Hz) | 4.68 | 10.58 OUT |
| relay burst fraction, acted (winner / other) | n/a in the 3-thread run | 0.18 / 0.15 (none trials 0.25 / 0.25) |
| premature | 0 | 0 |
| rest-window splits | 8/32 (25%) | 12/32 (38%) |
| motor follows | 26/26 | 27/27 |
| wrong (striatal / read-out) | 3 (3 / 0) | 3 (3 / 0) |
| rest motor L5 / D1 / D2 | 6.80 / 2.75 / 1.75 | 9.86 / 4.62 / 2.27 |
| range | all in | D1 OUT |
FAIL. Doubling both relay inputs raises everything (relay x3, motor L5 floor 6.8 -> 9.9): the ratio rises (1.41 -> 1.53) but the
spread rises with it (0.20 -> 0.28), so the distance does not move (1.00 -> 1.03). Distance <= 1.2: P2 not run; heavy lane stopped
(per review 23:00). Relay rest 10.6 Hz is out of its 3-6 Hz bound; D1 out of range (relay -> motor cortex -> striatum).
- B bench: B0 done (bg 1.0, floor 4.47); restarted at 7 workers x 1 thread (cores free after P1), finished runs reused.

## 19 Nov 2026, 23:15: acetylcholine powered, seeds 4-5 -> verdict over seeds 1-5: FAIL
- Seeds 4 / 5 (dt 0.05, 10 s, +0.12 nA from 5 s): levels 1.37 / 1.36; CA1 theta ratio 12.86 -> 9.41 (x0.73) / 11.52 -> 16.49 (x1.43).
- Over seeds 1-5: mean theta ratio 11.51 -> 13.85, x1.20 (needs >= 1.3); levels 1.35-1.38 (all > 1.3); cortex 9.32 -> 10.39 Hz
  (not lower); per seed x1.11 / 1.21 / 1.62 / 0.73 / 1.43; SE of the log ratio 0.136. FAIL, threshold unchanged; README updated
  (stage 4 stays 3 of 5 with sleep's powered PASS counted as in the Version 1 note).
- P1 and B started 23:15 (the queue's process check matched its own command line; started by hand).

## 19 Nov 2026, 23:10: review 23:00 applied (N4 accepted, not merged; P1 and B prepared)
- probe_decision --gpi-relay (scale on GPi -> motor relay, both halves). brain/batches/p1.sh: P1 = --gpi-relay 2 --cb-relay 2, the
  N3 setting otherwise (seed-3 end weights, brain seed 3, 32 trials, dt 0.05); P2 (+ --d1gpi 2) runs straight after only if
  1.2 < distance < 2.2. P1 at 8 threads, not 10: the B bench uses the other two cores (processes x threads <= 10).
- readout_bench.py: --basket-x (basket -> L5 own channel and basket -> pyramids), --leak-x (L5 pas conductance), --bg now scales
  the whole generated excitatory background (cortical trains and the pyramids' noise E); a conductance budget over every input
  (generated ones included), E and I, winner / loser and rest. b_bench.py tunes bg per condition to an L5 floor of 4.5 +- 0.3 Hz
  (secant, up to 6 runs of 32 trials) and writes diag/B_bench.txt. Smoke (B3, bg 0.8, 2 trials): floor 10.8 Hz; budget rest E 0.52,
  I 2.15 uS*Hz (I/E 4.1 with the generated inputs counted; the N8 table's 10:1 counted only the connected sources).
- Stopped a stale watcher from 15 Nov (it waited on rec_full_tc1 and matched itself).

## 19 Nov 2026, 22:30: N4 (branch fix-onesided, e384a7a + scripts): the one-sided brain without the same-side callosal loop
- Count (one-sided brain as run_task builds it, seed 1): callosal NetCons 6600 on main -> 0 on the branch.
- One-sided rates over 3 s (500-3000 ms, background input, no learning; dt 0.05), main -> branch, populations moving > 10% (7 of 48):
  striatal FS 0.25 -> 0.49 Hz (+96%), association Martinotti 6.46 -> 7.78 (+21%), D2 3.32 -> 3.87 (+16%), D1 3.55 -> 4.12 (+16%),
  cerebellar basket 8.50 -> 9.79 (+15%), motor relay 4.62 -> 5.27 (+14%), mediodorsal relay 2.50 -> 2.80 (+12%). The striatal rest
  rates rise (the gate wants rest D1 < 2 Hz: this will matter for the fresh seeds).
- sensory_cortex region test (dt 0.025): PASS.
- Powered corpus callosum (3 seeds x 10 s, dt 0.05, sensory g_callosal 8): PASS: with 0.090 / 0.097 / 0.079 (mean 0.088), without
  -0.004 / 0.014 / -0.011 (mean -0.000); difference +0.089, SE 0.003 (27 SE; needs 3); every population in range.
- run_brain --test stability (two-sided, dt 0.05): PASS (10 s, every population in range); signatures PASS.
- Not merged (merges with the read-out fix, before the three fresh seeds).

## 19 Nov 2026, 21:30: N8 calibration fails on all three numbers -> stopped, per review 21:00
- Bench: ratio 1.24 (brain 1.3-1.5), SD of log 0.09-0.12 (brain 0.15-0.25), L5 floor 4.5 Hz (brain 5-7). Drive table beside the
  brain's (diag/N8_bench.txt): L2/3 -> L5 matches (+0.108 / +0.091 vs +0.112 / +0.093); basket inhibition 20-25% weaker, Martinotti
  60% weaker; the loser's extra own-channel inhibition half the brain's (-0.11 vs -0.24).
- Missing inputs: (1) the trial-to-trial variation of the relay message and the correlated (volley) input -> spread; (2) the real
  cortical inputs (prefrontal feedforward, the same-side callosal loop) replaced by generated Poisson, plus an apical feedback input
  motor cortex lacks in the brain -> floor; (3) open loop: no motor L5 -> striatum -> GPi -> relay feedback within the trial -> ratio.
  A faithful bench would replay the brain's recorded relay and prefrontal trains per trial (the striatal replay mode, for motor cortex).
- No conditions were run. The bench script is kept (with a drive table) for a replay version if wanted.

## 19 Nov 2026, 21:05: review 21:00: no more whole-brain gain probes; N8 bench started
- readout_bench.py (motor_cortex region alone; two groups of 60 relay sources wired half to half at the connectome scale 2.0;
  its own generated thalamic trains silenced; generated cortical background as the region test has it). Smoke (8 trials,
  W / L 5.5 / 1.9): ratio 1.19, SD 0.12, L5 floor 4.5 Hz (5.4 min with N4 sharing the cores). Calibration with 32 trials
  running; 64 trials per condition would take ~40 min each, so the conditions use 32 (the brain probes' n).
- Seconds per trial, 3 vs 10 threads (from runs already made): full one-sided brain, learned weights, dt 0.05: N3e / N3f / base
  at 3 threads each, three side by side: 32 trials in ~165 min each -> ~310 s per trial per run (3 runs at once: ~103 s per
  trial of throughput); N3a / N3b at 5 threads, two side by side: ~100 min / 32 -> ~190 s per trial each; S-D seed runs at
  10 threads alone: ~110 s per trial (sd_full_tc2: 77 trials 05:02-07:18 -> ~106 s). So three side by side at 3 threads give
  ~103 s of throughput per trial against ~106 s at 10 threads alone: about the same.

## 19 Nov 2026, 20:30: N3e / N3f (motor cortex g_compete; seed-3 end weights, brain seed 3, 32 trials, dt 0.05, 3 threads each)
| g_compete | geo-mean ratio | SD log | distance | under 1.15 | rest-window splits | motor follows | wrong (striatal / read-out) | rest L5 / relay / GPi / D1 / D2 | range |
| 2.0 (baseline re-run) | 1.41 | 0.20 | 1.00 SD | 22% (6 none) | 8/32 (25%) | 26/26 | 3 (3 / 0) | 6.80 / 4.68 / 59.2 / 2.75 / 1.75 | all in |
| 4.0 (N3e) | 1.38 | 0.22 | 0.85 SD | 25% (8 none) | 15/32 (47%) | 24/24 | 2 (2 / 0) | 6.00 / 4.81 / 58.9 / 2.10 / 1.10 | all in |
| 8.0 (N3f) | 1.42 | 0.32 | 0.66 SD | 28% (6 none) | 21/32 (66%) | 23/26 | 6 (3 / 3) | 4.58 / 5.12 / 61.0 / 1.31 / 0.82 | all in |
Own-channel basket drive onto the L5 halves (winner / other, acted): 2.0 -1.25 / -1.51; 4.0 -3.00 / -3.73; 8.0 -6.61 / -8.34.
Premature 0 in all. NEITHER passes (distance >= 2.2 SD): stronger competition deepens the inhibition on both halves but widens
the spread of the ratio (SD 0.20 -> 0.32) and makes the halves split by themselves at rest (25% -> 66%); at 8.0 motor cortex
reads out against the striatal winner 3 times. Per review 15:05: report; the next probe (4.0 with N3b) is not run unasked.
(The 3-thread baseline gives 1.00 SD against N3a's 1.18 at 5 threads: within the run-to-run scatter.)
- N4 started automatically after N3e / N3f (brain/batches/n3ef.sh). Acetylcholine seeds 4-5 queued after N4 (heavy lane idle otherwise).

## 19 Nov 2026, 18:15: review 18:10 applied
- Sleep powered PASS stands. Acetylcholine powered: provisional (x1.30 on three seeds; SE 0.114 > 0.095): brain seeds 4 and 5 to
  run (brain/batches/ach_seeds45.sh, side by side, 5 threads), verdict = mean over seeds 1-5, threshold unchanged, no seeds beyond 5.
  Not on the critical path: after N3e / N3f, the confirmation (if a candidate passes) and N4. README marks it provisional.
- Fixed (my error): the 2 s smoke had written the verdict files (brain_*_powered.txt held smoke numbers 15:13-17:39). Smoke now
  writes only diag/powered_smoke_*.txt; per-seed values are kept in brain_*_powered_seeds.json (seeded with seeds 1-3) and merged
  on write, so seeds 4 and 5 can run side by side and join the verdict.

## 19 Nov 2026, 17:45: powered acetylcholine and sleep (HEAD, dt 0.05, seeds 1-3, 10 s): both PASS
- acetylcholine: levels 1.35 / 1.38 / 1.38; mean CA1 theta ratio 11.07 -> 14.44 (x1.30, needs >= 1.3: at the line; per seed x1.11,
  x1.21, x1.62); cortex L2/3 9.38 -> 10.34 Hz. SE of the log ratio 0.114, above the 0.095 the design aimed for: a marginal pass.
- sleep: levels 0.057 / 0.055 / 0.064 (seed 3 above 0.06, flagged; condition < 0.5 met); spindle power 1.27 -> 2.23 (x1.76);
  synchrony 1.33 -> 1.38; bursts 0.01 -> 0.54. SE 0.078.
- README: the re-powering, its reason (N7) and this table added in the Version 1 section; the single-seed rows keep their FAILs,
  marked as single-seed.

## 19 Nov 2026, 15:15: review 15:05 applied (the loss is inside motor cortex)
- N3c's 6 wrong actions: all 6 striatal errors (D1 winner on the wrong side), 0 read-out errors (from the N3c trial lines).
- Probe: --compete (motor cortex g_compete), the fraction of 400 ms rest windows in which one motor L5 half exceeds the other by
  1.15, wrong actions split into striatal / read-out errors (with the existing motor-follows, rest rates, range check, basket drive).
- Queue reordered: N3e (g_compete 4.0), N3f (8.0) and a baseline (2.0) re-run, side by side at 3 threads each (the rest-split
  number for 2.0 must be measured; N3a predates it), then N4 (brain/batches/n3ef.sh, after the powered tests).
- If a candidate passes: the confirmation of review 15:05 (three learned brains, 32 trials each at dt 0.05; seed 3 at 0.025;
  motor_cortex region, cortex-thalamus, motor-loops) follows without waiting; then stop with the table.

## 19 Nov 2026, 14:50: powered batch restarted; N4 prepared and queued
- The powered batch's 1 s smoke failed (the first half's window starts at 500 ms, so 1 s left it empty: FFT of 0 points): the
  smoke length is now 2 s; batch restarted 14:47. The 10 s runs themselves were never started with the bad length.
- N4 (branch fix-onesided, brain/batches/n4.sh there): one-sided callosal count and rates with (main) vs without (branch) the
  same-side loop, 3 s side by side; sensory_cortex region test; powered corpus-callosum once (dt 0.05); two-sided stability
  (dt 0.05). Queued after the powered tests.

## 19 Nov 2026, 14:45: N3c / N3d (seed-3 end weights, brain seed 3, 32 trials, dt 0.05); readout_dprime table (diag/N3_dprime.txt)
| probe | geo-mean ratio | SD log | distance to 1.15 | under 1.15 | relay w / o | motor w / o | rest L5 / relay / GPi / D1 / D2 | out of range |
| N3a baseline | 1.42 | 0.18 | 1.18 SD | 6% | 5.5 / 1.9 | 7.7 / 5.2 | (not printed then) | (not checked then) |
| N3b D1->GPi x2 | 1.53 | 0.21 | 1.37 SD | 9% | 5.5 / 1.1 | 7.2 / 5.0 | (not printed then) | (not checked then) |
| N3c tc 3.0 | 1.42 | 0.18 | 1.19 SD | 9% | 5.5 / 2.1 | 8.7 / 6.0 | 8.07 / 5.12 / 56.6 / 3.67 / 2.00 | L msn_d1 |
| N3d cerebellar->relay x1.5 | 1.35 | 0.21 | 0.77 SD | 25% | 10.6 / 5.1 | 9.9 / 7.2 | 9.88 / 10.82 / 54.4 / 4.93 / 2.53 | L msn_d1 |
- tc 3.0 lifts both motor halves (8.7 / 6.0): ratio unchanged. Cerebellar x1.5 doubles both relay halves (the input is the same on
  both), so the held half rises too: worse (0.77 SD, 8 of 32 no action). Only N3b's deeper pallidal pause helped (1.37 SD); none
  reaches 2.2. Premature 0 in all. D1 at rest out of range in N3c and N3d (3.7 / 4.9 Hz).

## 19 Nov 2026, 13:10: N7 done -> both tests re-powered (review 12:30); why the Mac sat idle 05:45-11:20
- N7 (dt 0.05, 4 s, re-calibrated stimuli; diag/N7_seeds.txt): 38c62c0 seed 2: ACh FAIL (theta 4.3 -> 4.0), sleep FAIL (1.36 -> 1.59,
  x1.17); seed 3: ACh FAIL (5.4 -> 4.7), sleep PASS (1.18 -> 2.28). HEAD seed 2: ACh FAIL (4.7 -> 4.4), sleep PASS (1.33 -> 2.07);
  seed 3: ACh PASS (3.9 -> 6.4), sleep PASS (0.94 -> 1.94; level 0.07, not valid); seed 4: ACh FAIL (4.2 -> 4.1), sleep PASS (1.23 ->
  2.08). By the rule fixed at 05:45 both single-seed tests cannot decide: they are re-powered.
- run_brain --powered (new): seeds 1-3, 10 s, stimulus from 5 s, the unchanged analysis per half, verdict from the means, thresholds
  unchanged, standard error of the log ratio printed; brain_acetylcholine_powered.txt / brain_sleep_powered.txt. Queued after N3c / N3d
  (brain/batches/powered.sh, with a 1 s smoke of each first).
- IDLE 05:45-11:20, the cause (mine): the watcher meant to wake me when N6a ended waited for N6a's summary file; the batch's summary
  step did not write it, so the watcher never fired, and N7 (specified in the 05:45 review) was not started until the owner's message
  at 11:19. Removed: watchers now wait on the processes ending, not on a result file; and a standing watcher on REVIEW.md wakes the
  session whenever a review is written, so a new instruction is read without waiting for a run to end.

## 19 Nov 2026, 11:30: N6a done; N7 and N3c/d set up (review 05:45: N6b dropped)
- N6a (HEAD, one setting put back, dt 0.05): parallel loops off -> sleep PASS (level 0.03, spindle 1.23 -> 2.35, x1.91); LAT_W
  0.006 -> sleep FAIL (level 0.07: NOT valid, > 0.06; spindle x1.42); TS_SCALE 0.2 -> sleep PASS (0.04, x1.66); cortex ->
  striatum x2 -> acetylcholine FAIL (theta 5.3 -> 3.0); shared fan-in off -> acetylcholine FAIL (5.2 -> 5.7, x1.10).
  (The batch's summary step did not write; N6a_results.txt written by hand from the five outputs.)
- Dev lane: re-score with the mouse rows: 35 of 73 (48%).
- N7 running (brain/batches/n7.sh): 38c62c0 seeds 2, 3 (worktrees bisect / bisect2, local config seed) and HEAD seeds 2, 3, 4
  (run_brain --seed, new; a test driver, not a model file), both tests, two runs side by side, 5 threads each.
- readout_dprime.py: reproduces the review's table (seed 1 1.36 / 0.17 / 0.97 SD; seed 2 1.41 / 0.26 / 0.79; seed 3 1.39 / 0.20 /
  0.97; N3a 1.42 / 0.18 / 1.18; N3b 1.53 / 0.21 / 1.37; T4 1.42 / 0.21 / 1.02). The probe now prints rest rates (motor L5, relay,
  GPi, D1, D2) and the populations out of range (N3a / N3b ran before that, so those columns are missing for them).
- N3c (tc 3.0) and N3d (--cb-relay 1.5, new probe option) queued after N7 (brain/batches/n3cd.sh).

## 19 Nov 2026, 05:00: N3a / N3b (seed-3 end weights, learning off, 32 trials, dt 0.05, brain seed 3)
- N3a baseline: correct 27, wrong 3, no action 2 (6%), premature 0; motor follows 30/30, L5 ratio mean 1.44; winner D1 24.6 Hz;
  rest D1 / D2 2.67 / 1.55 (D1 OUT); GPi winner / other median 22 / 70 Hz; relay winner / other median 5.5 / 1.9 (ratio 3.2).
  (In its learning run seed 3 had ~15% no action; with the end weights, here 2 of 32.)
- Drive onto the motor relay halves (uS*Hz per cell, winner / other; acted trials): GPi -0.139 / -0.433; cerebellar deep nuclei
  +0.316 / +0.315; motor L6 +0.070 / +0.070; reticular GABA-A -0.146 / -0.143, GABA-B -0.011 / -0.011. No-action trials: GPi
  -0.204 / -0.421 (the winner's pause shallower), deep nuclei +0.311 / +0.319, L6 and reticular unchanged. Bursts <= 0.04.
- Drive onto the motor L5 halves (acted): relay +0.145 / +0.051, L2/3 +0.112 / +0.093, prefrontal +0.032, own-channel basket
  -1.345 / -1.586, basket -> pyramids -1.26 / -1.26, Martinotti -0.32. No-action: relay +0.104 / +0.069, own-channel basket
  -1.315 / -1.457.
- ANSWER (one line): on no-action trials the non-selected relay half is driven by the cerebellar deep nuclei (+0.32, the same on
  both halves, the largest excitation onto the motor relay), not by rebound bursts (<= 0.02) nor cortical feedback (L6 +0.07);
  the non-selected motor half stays up because the relay's input to L5 is small (0.07-0.15) next to the basket inhibition
  (-1.3 to -1.6), so the halves split by their own competition, which is nearly even on those trials (-1.32 vs -1.46).
- N3b (D1 -> GPi x2, probe option): correct 27, wrong 2, no action 3; GPi winner / other median 14 / 69 Hz (expected < 10:
  not reached); relay ratio 4.5 (expected > 5: not reached); rest D1 / D2 2.55 / 1.29 (D1 OUT, as baseline); motor follows 29/29,
  L5 ratio 1.57. A deeper pause; no fewer no-action trials. Logs diag/N3a_baseline.log, diag/N3b_d1gpi2.log.

## 19 Nov 2026, 03:15: sleep validation; N3 started (review 03:05)
- Sleep at -0.30 nA (level 0.02, valid): ee5fb2c PASS (spindle 0.99 -> 1.61, x1.63; synchrony 1.30 -> 1.26), 7ca1d11 FAIL
  (1.57 -> 1.76, x1.12). So sleep has TWO breaks: 7ca1d11 (11 Nov, same commit as acetylcholine; 7ca1d11 and ad4424c fail,
  passing again at 01328b2 at the latest; 24382c1 between them not run) and 2b7a51f (17 Nov, the S-D setting; last good
  ee5fb2c, valid). Both breaks raise the waking relay's spindle-band power (1.16 -> 1.57 at 7ca1d11; 0.99 -> 1.20 at 2b7a51f).
- probe_decision: --brain-seed (the probe built every brain with config.json's seed 1; --seed set only the task, so seed 1's
  checkpoint matched by coincidence; the wiring check caught seed 3's).
- N3 smoke (2 trials): relay-drive readout works. In the no-action trial the relay half follows (3.3 / 0.7 Hz) but its drive
  onto the motor L5 half is +0.08 uS*Hz per cell against -1.2 of basket inhibition on each half.
- Running: N3a baseline and N3b (D1 -> GPi x2, probe option), 32 trials each, seed-3 end weights, learning off, dt 0.05.

## 19 Nov 2026, 02:55: N1 acetylcholine result; sleep needs valid points; N5 answers (review 01:20)
- Points (N1_bisect.txt, dt 0.05): 3543051, 42f73ea, 38c62c0 pass both; 7ca1d11, ad4424c, 01328b2, 963c69f, ee5fb2c,
  2b7a51f, d733a27 fail acetylcholine; sleep passes at 01328b2, 963c69f, ee5fb2c and fails at 7ca1d11, ad4424c, 2b7a51f, d733a27.
- ACETYLCHOLINE, first bad commit 7ca1d11 (11 Nov, "Phase 5: fix the striatal decision; phasic go cue"); last good 38c62c0.
  Every point at level 1.35 (valid). 38c62c0: CA1 theta 3.8 -> 5.3 (PASS); 7ca1d11: 6.4 -> 5.0 (FAIL), cortex L2/3 13.6 -> 14.1.
  Diff in two lines: cortex -> striatum pathways scale 2.0 -> 1.0 and striatal cortical fan-in made "shared" (region.port
  shared=, wire share=; each MSN's k split between the pathways reaching it: in the full brain about a third of the old
  drive); world.py phasic go cue (not used by run_brain).
  The quantity that reaches the hippocampus: the striatal non-motor channel's drive (channel 1: prefrontal + association L5 ->
  D1 / D2 -> GPi channel 1 -> mediodorsal relay -> prefrontal and association cortex -> association L2/3 -> entorhinal
  (CA3 / CA1)). Note the waking theta ratio itself rises at 7ca1d11 (first half 6.4 vs 3.8): the baseline moves, the
  acetylcholine step then lowers it. Not measured further; no fix.
- SLEEP: the driver reported first bad 2b7a51f (last good ee5fb2c), but four points ran at level 0.09 (> 0.06, outside the
  verified range): 7ca1d11 and ad4424c (FAIL), 963c69f and ee5fb2c (PASS). Valid points: 38c62c0, 01328b2 good; 2b7a51f,
  d733a27 bad. Re-running ee5fb2c and 7ca1d11 with -0.30 nA (brainstem table: <= 0.02) to make them count.
- Cortex synchrony 0.71 -> 1.30 between 01328b2 (14 Nov) and 963c69f (16 Nov); the commits there: f7dbfa9 (sensory surround
  inhibition x4, within-column gain 8), 553de16 (t2 -> t2 removed), fe98935 (S-A setting), 9d96f6b (bench). f7dbfa9 is the
  likely one (it moved sensory L2/3 from 11 to 3 Hz); not run.
- N5 (a) temperature: the "6.3" was my readout bug (read before the first cell was built; cells/base.py sets h.celsius 36):
  all measurements were at 36 C. Temperature terms: na.mod, kdr.mod (23 C, Q10 2.3: the cortical spike channels), hh2.mod
  (36 C, Q10 3), it.mod / it2.mod (24 C). (b) tau: was the 63% crossing toward the post-sag steady state (2.75 ms for l23);
  now an exponential fit from onset to the voltage minimum (Allen method): l23 5.8, l4 7.8, l5 3.8, l6 5.6, basket 2.0,
  martinotti 6.6 ms, still below every target range (10-40 ms). Trace: realism/figures/l23_tau_fit.png (V dips to -70.1 at
  22 ms, then sags back). Scorecard unchanged: 34 of 65 (52%). Branch realism af51035.

## 19 Nov 2026, 00:00: N5 (dev lane, branch realism, worktree ../brain-sim-realism): R0 cell scorecard baseline
- measure_cell.py: standard protocols (rest, input resistance, tau, sag, rebound, rheobase, f-I, adaptation, first-spike
  latency / threshold / amplitude / half-width / AHP), Allen units. The model runs at h.celsius 6.3 (NEURON default);
  the targets are acute slices at ~34 C: recorded in SCORE.md.
- Targets: allensdk would not install (Python 3.14, no setuptools in a fresh venv; nothing went into ~/neuro-env). The two
  tables allensdk reads (ApiCellTypesSpecimenDetail, 2333 specimens; EphysFeature, 2336 rows) fetched with curl into
  ~/.allen_celltypes_cache (Python's urllib cannot verify certificates here), kept as downloaded. build_targets_allen.py
  computes 10th-90th percentiles: 65 rows, 6 cortical types (human spiny by layer; mouse Pvalb / Sst aspiny).
- Baseline: 34 of 65 verified targets in range (52%): basket 6/11, l23 4/11, l4 4/11, l5 5/11, l6 6/10, martinotti 9/11.
  OUT most often: tau (6 of 6 types; the model's ~3 ms against 10-40 ms), AHP (5), threshold (4), sag (4), rheobase (3).
  SCORE.md and brain/results/realism_scorecard.txt on branch realism (bc57e87). Subcortical (NeuroElectro) and
  hippocampal (Hippocampome) targets not yet.

## 18 Nov 2026, 23:35: phase 2 started (reviews 22:10, 23:25)
- N1: worktree ../brain-sim-bisect (throwaway; local config scale 1.0, dt 0.05; stimuli by the review's rule). Point (a)
  3543051 running (acetylcholine + sleep side by side, 5 threads each). brain/diag_scripts/bisect_point.sh runs one point
  (checkout, nrnivmodl, config, stimulus, both tests) and appends a line to brain/results/diag/N1_bisect.txt. Note: 3543051
  has no BRAIN_SCALE / BRAIN_DT, so the worktree's config.json carries scale 1.0 and dt 0.05.
- N2: done by the strategy chat (diag/N2_noaction.txt).
- N3 code (main, probe only): probe_decision --relay-drive (per relay half and motor L5 half, winner / other, acted vs
  no-action: rate, bursts = ISIs < 6 ms as thalamus._burst_fraction counts them for the sleep test, drive by source) and
  --d1gpi X (scales the D1 -> GPi weights after the build; no model change).
- N4 code (branch fix-onesided, worktree ../brain-sim-onesided, e384a7a): a one-sided brain builds no callosum-loop pathways;
  the cerebellar cross pathways are KEPT (they are also cross=True; dropping them would cut the cerebellar loop out of the
  stage-5 brain, a far bigger change than the same-side callosal loop); sensory g_callosal 8. Runs after N3.

## 18 Nov 2026, 21:55: S-D seed 3 FAIL; Version 1 closed (tag v1-18nov)
- Seed 3 (naive, dt 0.05): fail certain at trial 120. Trials 41-80: 29 correct (needs 30, and > 28 of 1-40); 61-120: 44 (needs 45
  and > 43 of 1-60). Blocks of 20: 14/4/2, 14/3/3, 15/2/3, 14/1/5, 14/2/4, 16/1/3. Early warnings: none. Weight test PASS (ch1
  A-B +2.18, ch2 B-A +1.91), dopamine 4.5 Hz. Flat at ~72-73% from the first block; ~15% no action holds it under 75%.
- Stage 5: 2 of 3 seeds (seed 1 trial 77, seed 2 trial 79). Setting not changed on the failed seed (review 12:55 / 15:58).

## Version 1 table (all on the final setting; dt as marked)
| Stage | Test | Verdict | dt |
|---|---|---|---|
| 1 | 22 cell types | 22 PASS (also at 0.05) | 0.025 |
| 2 | 9 regions | 9 PASS | 0.025 |
| 3 | 6 loops | 6 PASS | 0.025 |
| 3 | corpus callosum (powered) | FAIL: +0.014, 0.7 SE (needs 3 SE) | 0.025 |
| 4 | stability, signatures, Parkinson | 3 PASS | 0.025 |
| 4 | acetylcholine | FAIL: level 1.35, theta 4.5 -> 4.3 (needs x1.3) | 0.05 |
| 4 | sleep | FAIL: level 0.04, spindle x1.47 (needs x1.5) | 0.05 |
| 5 | S-D seed 1 / 2 / 3 | PASS (t77) / PASS (t79) / FAIL (29 of 41-80, 44 of 61-120) | 0.05 |
| 5 | learned brain, 16 trials | holds, weaker: 12 of 16 correct, no action 3 | 0.025 |
Running now: nothing.

## 18 Nov 2026, 18:15: S-D seed 2 PASS
- Passed at trial 79 by the 80-trial criterion (30 correct of trials 41-79; trials 1-40: 24). Blocks of 20: 10/4/6, 14/0/6,
  15/3/2, 15/2/2 (correct / wrong / none). Early warning at 20 and 40: none. Weight test PASS (ch1 A-B +1.54, ch2 B-A +1.64;
  A -> action 1 D1 1.82 vs 0.38; B -> action 2 2.01 vs 0.28). Dopamine 4.5 Hz. Log sd_full_tc2_s2.log, ckpt kept (_pass).
- README per review 15:58: dt 0.025 row written in full ("holds, weaker"); same-side callosal loop under simplifications.

## 18 Nov 2026, 15:45: T4 learned check at dt 0.025; callosal synapse count; g_callosal reverted
- T4 (S-D trial-77 weights, learning off, 16 trials, dt 0.025, started before fb96b50): acted 13, correct 12, wrong 1, no action
  3/16 (19%), premature 0, motor follows 13/13, L5 ratio mean 1.45, winner D1 22.8 Hz, rest D1 / D2 2.88 / 1.57. The learned
  decision holds at dt 0.025 (at 0.05 the same weights gave 16/16 correct, 0 no action).
- Review 14:55 count: the one-sided brain as run_task builds it (seed 1) has 6600 NetCons on callosal ports (labels
  L.<area>.l23 -> L.<area>:callosal for all four cortical areas: with one side, the cross-hemisphere pathways resolve to the
  same side). Not 0 -> stage 5 has priority: sensory g_callosal reverted to 1 (this commit); the powered test that was running
  on g 8 was stopped. Callosum = open item (one seed, 10 s, dt 0.05: without -0.004, g 2 0.039, g 4 0.035, g 8 0.090).
  S-D seed 1 and T4 ran at g 1 and stand. The model is again the S-D seed-1 model.
- T5 now: S-D seed 2 (smoke, then 120 max), then seed 3; reported as each ends.

## 18 Nov 2026, 13:50: T2 acetylcholine and sleep reruns (dt 0.05, re-calibrated stimuli): both FAIL -> open items
- acetylcholine (+0.12 nA): level 1.35 (= the verified level), CA1 theta ratio 4.5 -> 4.3 (needs x1.3), cortex L2/3 9.1 -> 9.5.
  At the verified level the theta response is absent: a real loss of the hippocampal response (review 10:55), not a stimulus
  matter. Open item; no second attempt today (review 13:25). Earlier (dt 0.025, 0.08 nA): level 1.28, theta 4.0 -> 4.5.
- sleep (-0.20 nA): level 0.04 (<= 0.06 verified), cortex synchrony 1.30 -> 1.32, relay spindle-band power 1.18 -> 1.74 (x1.47,
  needs x1.5), relay bursts 0.01 -> 0.48. Narrow miss on the spindle criterion. Open item. 7 Nov PASS: 0.78 -> 1.57 (x2.0),
  synchrony 0.75 -> 0.66; the waking relay now carries more spindle-band power (1.18 vs 0.78).
- Viewer index.html restyled (Apple HIG controls), committed with the README clause.

## 18 Nov 2026, 13:25: T1 recording done (replay/sd_learned)
- run_task --load-ckpt sd_full_tc2_pass.npz (trial 77 weights) --no-learning, full brain, seed 1, dt 0.05, 4 trials,
  BRAIN_LIVE_RECORD=replay/sd_learned. No "[live feed switched off]" / "[live recording stopped]" lines.
- brain/results/replay/sd_learned/: meta.json (166 kB), frames.jsonl (4.4 MB), learn.json.
- Trials (stimulus, action, outcome, start time t0 / go cue / response end / trial end, ms):
  1 A -> action 1 correct, +0.20 nA (burst), 1000 / 1300 / 1700 / 2300
  2 A -> action 1 correct, +0.20 nA, 2300 / 2600 / 3000 / 3600
  3 A -> action 1 correct, +0.20 nA, 3600 / 3900 / 4300 / 4900
  4 B -> action 2 correct, +0.20 nA, 4900 / 5200 / 5600 / 6200   (run ends 6400; dopamine cells 5.0 Hz at the end)
  (value table starts empty, so each correct outcome gives the full burst)
- T2: acetylcholine (+0.12 nA) and sleep (-0.20 nA) reruns, dt 0.05, 5 threads each, started 13:20.

## 18 Nov 2026, 13:40: S-E results so far, clamp table, viewer committed
- run_all (dt 0.025, scale 1.0, final setting): 37/38 PASS; corpus_callosum FAIL (powered: with -0.007, without -0.021,
  diff +0.014, SE 0.020, 0.7 SE; needs 3 SE).
- run_brain (dt 0.025): stability PASS (10 s, every population in range), signatures PASS, parkinson PASS (dopamine 0.00,
  D2 3.7 -> 37.9 Hz, GPi 52 -> 80, motor relay 4.4 -> 3.8), acetylcholine FAIL (level 1.28, theta 4.0 -> 4.5, cortex
  9.5 -> 9.3), sleep FAIL (level 0.19, synchrony 1.33 -> 1.28, spindle 1.15 -> 1.52, bursts 0.01 -> 0.38).
- Clamp table, brainstem alone, level in the second half (dt 0.05 / 0.025):
  ACh clamp +0.08: 1.21 / 1.28; +0.10: 1.30 / 1.32; +0.12: 1.35 / 1.41; +0.16: 1.51 / 1.50.
  NA + ACh clamp -0.15: mean 0.06 (NA 0.02, ACh 0.11); -0.20: 0.02; -0.30: 0.02; -0.40: 0.02 (dt 0.05; 0.025 the same at -0.15).
  Chosen: ACh +0.12 (smallest >= 1.35), sleep -0.20 (-0.15 is at the 0.06 edge alone and gave 0.19 in the whole brain).
  Criteria unchanged. Reruns at dt 0.05 next.
- Viewer (3D, anatomy, recording option) committed with the README paragraph (d581b91).

## 18 Nov 2026, 07:20: S-D PASS (stage 5 at scale 1.0)
- Passed at trial 77 by the 80-trial criterion: trials 41-77 31 correct / 1 wrong / 5 none; trials 1-40 30 / 1 / 9.
- Weight test PASS (ch1 A-B +1.14, ch2 B-A +1.35); dopamine 4.5 Hz; stimulus decodable 100%. README 26, tag pass-SD-18nov.
- Next, S-E on this code: run_all (cells, regions, loops incl. the powered callosum), run_brain --test all, the callosal
  fix if the powered test fails (cortex module only), a 16-trial in-brain check at dt 0.025 with the learned weights.

## 18 Nov 2026, 05:45: S-D attempt 2 at trial 20
- Pre-tests at tc 2.0 (dt 0.025): basal_ganglia, basal_ganglia-thalamus, cortex-thalamus, motor-loops: 4/4 PASS. Smoke ran.
- Trials 1-20: 16 correct, 1 wrong, 3 no action (attempt 1: 11 / 5 / 4). Clean striatal winners on every trial.
- Early warning at 20: one sign, "out of range: L.basal_ganglia.msn_d1" (the D1 population's mean over the last 20 s, with
  the non-motor channel at ~25 Hz in each window and rest 1-11 Hz). One sign: the run goes on (two stop it). Report at 40.

## 18 Nov 2026, 04:35: tc probes with the learned weights -> tc 2.0; fresh S-D
- tc 1.5: no action 3/16 (19%), premature 0, acted 13/13 correct, L5 ratio >= 1.15 13/16, rest 3.42 / 5.15.
- tc 2.0: no action 0/16, premature 0, 16/16 correct, motor follows 16/16, L5 ratio 1.55, rest 3.55 / 4.78.
- Rule (review 02:55): lower tc with no action < 15% and premature 0 = 2.0. Written into the connectome (README 25).
  Rest in the learned state is > 2 Hz at both (not in this rule; watched in S-D).
- start_sd.sh: tests basal_ganglia, basal_ganglia-thalamus, motor-loops, cortex-thalamus; smoke; S-D sd_full_tc2 (fresh name,
  no checkpoint to resume from). Fallback if it fails: WAITING with the last 40 trial lines (review 02:55).

## 18 Nov 2026, 03:45: S-D attempt 1 FAIL at trial 111 (fail certain); the striatum learned, the read-out drops trials
- trials 1-40: 23 correct / 8 wrong / 9 none; 41-80: 27 / 1 / 12 (pass-at-80 needs 30); 81-111: 23 / 0 / 8.
  Correct of acted from trial 41: 98% (50/51). Weight test PASS (A1 1.34, A2 0.50, B1 0.47, B2 1.71). Dopamine 4.4 Hz.
- No-action trials after 40: 20 (A 7, B 13), each with a clean striatal choice, motor halves nearly equal. Acted after 40:
  action 1 30, action 2 21. README 24. Kept: sd_full_tc1.log, ckpt/sd_full_tc1.npz, task_sd_full_tc1.txt.
- Review 02:55 rule (same picture): probes tc 1.5 and 2.0, 16 trials, no learning, S-D weights loaded (probe --load-ckpt,
  seed 1; wiring check passed: 14400 synapses, starting weights equal). Then a FRESH S-D at the lower tc with no action
  < 15% and premature 0, after rerunning motor-loops and cortex-thalamus at that tc. Neither: WAITING with motor / relay
  rates on no-action trials by action.

## 18 Nov 2026, 00:20: S-D running
- Pre-tests with the S-D setting (dt 0.025): basal_ganglia region PASS, basal_ganglia-thalamus PASS, motor-loops PASS.
- Smoke (2 trials) ran to its summary (D1 20/0 -> action 1 correct; 2/20 -> no action); the script read its exit code 1
  (2-trial learning tests always fail) as a crash: fixed (summary line, no traceback), S-D started directly.
- S-D: full one-sided brain, 120 trials, naive, dt 0.05, 10 threads, live feed, pass-at-80, checkpoint per trial
  (brain/results/ckpt/sd_full.npz), early warning at 20 / 40, watchdog. ~3-4 min per trial expected.

## 17 Nov 2026, 23:55: go x0.3 probes; S-D started
- Lateral x3, go x0.3: no action 4/16 (25%), premature 0, rest 1.72 / 1.81, winner D1 19.1, motor follows 11/12, actions 5/7.
- Lateral x4, go x0.3: no action 3/16 (19%), premature 0, rest 1.80 / 1.89, winner D1 18.5, motor follows 13/13, actions 7/6.
- Review 23:30 rule: 15-25% no action with all else in range -> S-D anyway with that setting ("gate at 15-25% no action,
  S-D started"; the pass is judged on S-D). Chosen: lateral x4 (fewer no-action trials). Written into the model:
  PARALLEL_LOOPS True, LAT_W 0.024, TS_SCALE 0.3, motor relay -> motor cortex 1.0 (README 23).
- S-D: brain/batches/start_sd.sh: basal_ganglia + basal_ganglia-thalamus + motor-loops tests (dt 0.025), 2-trial smoke,
  then run_task full brain, 120 trials, naive, dt 0.05, 10 threads, live feed, pass-at-80, checkpoints, early warning,
  under watch_run.sh. Log: brain/results/sd_full.log.
- Fallback if S-D fails (written before it starts, PLAN): early warning on no action / weak winner -> thalamocortical
  gain probes (tc 1.5 and 2.0 side by side, 16 trials) as in review 23:30; channel bias > 75% -> cycle-target homeostasis
  settled in the brain (run_task --settle-only, then --homeo-g0); a test failing before S-D -> stop and report.

## 17 Nov 2026, 23:00: P4 / P5 (parallel loops, go x0.25, dt 0.05, 16 trials, naive): the channels separate
- Lateral x3 (LAT_W 0.018): clean winners on nearly every trial (16/1, 2/15, 15/1, 1/14 ...); no action 7/16, premature 0,
  rest D1 / D2 0.87 / 0.92, winner D1 13.9 Hz, motor follows 9/9, L5 ratio >= 1.15 on 9/16; acted: action 1 3, action 2 6.
  Inhibition 0.226 per Hz from the other action channel, 0 from the non-motor channel. FAIL (no action, winner < 15).
- Lateral x4 (0.024): no action 6/16, rest 1.49 / 1.52, winner 14.1, motor follows 10/10; action 1 6, action 2 4.
  0.300 per Hz. FAIL (no action, winner < 15). No lock-in into the next trial's rest in either.
- No-action trials have clean winners too (13/3, 15/2, 13/2 with GPi ~0.6-0.65 of pre-cue): the winner is just short.
- Rule (review 21:10): clean winner (ratio >= 3) but < 15 Hz -> go x0.3 once with the same lateral: running x3 and x4.

## 17 Nov 2026, 22:10: review 21:10 applied
- P3 (go x0.3) stopped (review: raising the go cue does not change the competition's loop gain, ~0.64 < 1).
- dt 0.05 test (worktree ../brain-sim-dt05, run_all at scale 1.0): all 22 cells, 9 regions and 6 loops PASS
  (olive-cerebellum, thalamus-reticular, basal_ganglia-thalamus, cortex-thalamus, motor-loops, cortex-hippocampus).
  The powered callosum test (fails at 0.025 too) was stopped to free its cores. BRAIN_DT / --dt added (config keeps
  0.025; tests unchanged); probes and S-D use 0.05; the passing setting gets a 16-trial check at 0.025 in S-E.
- probe_decision --early8: stop after 8 trials if >= 5 had no action.
- Running: P4 (lateral x3, LAT_W 0.018) and P5 (x4, 0.024), parallel loops, go x0.25, tc 1.0, naive, 5 threads each.

## 17 Nov 2026, 20:55: P1 / P2 (full brain, parallel loops, tc 1.0, 16 trials, no learning): reading holds, gate fails
- Inhibition onto the action channels by source: from the non-motor channel 0.000 in both (it fires 19-22 Hz at the
  cue, 4.6-5.3 at rest), from the other action channel 0.075 per Hz (review's 0.079). The third channel is out.
- P1 (go 0.2): no action 10/16, premature 0, rest D1 / D2 1.27 / 1.07 (OK), winner D1 8.3 Hz, motor follows 6/6,
  L5 ratio >= 1.15 on 6/16; acted: action 1 5, action 2 1. FAIL (no action, winner).
- P2 (go 0.25): no action 9/16, rest 2.17 / 2.28 (OUT), winner 10.9 Hz, motor follows 5/7 (71%); action 1 4, action 2 3.
  FAIL. The channels still separate weakly: typical 9/10, 8/10, 11/11, 10/10 Hz with GPi 0.8-0.9 of pre-cue.
- Per review step 5: winner < 12 Hz in P2 -> go x0.3 once (P3, 8 threads), then stop and report.

## 17 Nov 2026, 18:45: RETHINK applied (review 18:20)
- Stopped: lateral sweep, window/cycle homeostasis bench sessions, the lateral-x2 brain probe (logs kept).
- Every decision readout now prints the non-motor channel (channel 1): world.nonmotor_trace; run_task and probe_decision
  trial lines (D1 and GPi of action 1 / action 2 / non-motor, non-motor rest rate); probe table of D1 -> D1 inhibition
  onto each action channel by source channel.
- basal_ganglia.PARALLEL_LOOPS (off by default): D1 -> D1 inhibition only between channels 0 and 2; prefrontal L5 ->
  channel 1 only (connectome.motor_loop_excluded, filtered in assembly.Brain). probe_decision --parallel-loops, --go-scale.
- Smoke (2 trials, full brain, tc 1.0, parallel loops): inhibition onto the action channels from the non-motor channel
  0.000 (it fires 17-19 Hz at the cue), from the other action channel 0.073-0.075 per Hz (review's reading: 0.079):
  the reading holds. Both trials acted, motor followed 2/2, rest D1 / D2 2.96 / 3.33 (2 trials only).
- Running: P1 = parallel loops, P2 = parallel loops + go x0.25 (16 trials, no learning, tc 1.0, 4 threads each);
  dt 0.05 test: run_all at scale 1.0 in the worktree ../brain-sim-dt05 (config dt 0.05, 2 threads, results there).

## 17 Nov 2026, 16:20: window-target homeostasis: the window is met, rest is not; review 16:00
- Window target (D1 9.77 / D2 5.74), 20 mini-trials: D1 window 8-14 Hz in the last 10 (avg 8.8-11), gains D1 1.39 /
  D2 1.34, but rest D1 1.6-5.2 and D2 0.6-6.2 Hz (> 2 most trials). Not steady at the limit.
- Mini vs full settling (cycle target, the 5% check): full trials settled steady after 14 at g 1.15 / 1.12; mini-trials
  (old 15% step) did not settle (1.40 / 1.28): FAIL of the 5% check, though the mini run was not settled.
- Review 16:00: the drive is there, the channels tie (8.3/7.6, 11.8/10.7 ...; GPi 0.63-0.70 of pre-cue): a rate target
  cannot split them; test D1->D1 lateral inhibition x1.5 / x2 / x3 (LAT_W 0.009 / 0.012 / 0.018) at the nominal point,
  and x2 at (0.75, 0.4) without homeostasis; watch the c = 0 split for lock-in (0.024 locked in Step 2c).
- Per-trial rest of acted vs no-action trials: not in the existing logs (only session means were saved); bench
  sessions now record per-trial rest and both channels' D1 (json per_trial); brain/analyze_replay.py tabulates it.
- Each lateral session settles fresh (20 mini-trials): the only settled window-target gains are inside the running
  c = 0 session, saved at its end. Stopped: window-target c = 0.4 / 0.8 (fail on rest).

## 17 Nov 2026, 15:20: homeostasis, nominal case (cycle target): settles by firing at rest
- 20 mini-trials, tc-1.0 replay, cortex 0.875: gains oscillated (1.00 -> 1.57 -> 1.07 -> 1.40; 15% step with a lagging
  4-trial average), not steady at the limit (D1 1.30-1.40, D2 1.28). Rest / window split at the end (review 13:55):
  whole-cycle D1 ~4.3 Hz (target 4.37) = rest 2.0-3.6 Hz + response window ~7 Hz (est.); D2 rest 3-6 Hz. The target was
  met by rest firing (> 2 Hz), the window stayed far below a 15 Hz winner. -> fails the gate on rest.
- Prescribed fix applied: --homeo-target window, targets D1 9.77 / D2 5.74 Hz (the S-A pass's response-window means of
  the action-channel cells); settling damped (eta 0.2, step <= 10%). c = 0 cycle-target session left running for its
  no-action count; its c = 0.4 / 0.8 sessions stopped (they fail on rest).
- Running: window-target smoke, then the nominal window-target case at c = 0 / 0.4 / 0.8 (3 x 2 threads);
  full-trial settle comparison (cycle target, old settling) still running.

## 17 Nov 2026, 14:20: tc-1.0 replay sweep (c = 0, 40 trials; none / rest D1 / D2): no point passes
- (0.75, 0.4) 80% 1.36/1.41; (0.75, 0.5) 68% 1.43/1.46; (1.0, 0.2) 100% 2.58/3.57; (1.0, 0.3) 92% 2.66/3.70;
  (1.25, 0.2) 98% 3.84/6.83; (1.25, 0.3) 88% 3.93/7.00; (1.5, 0.2) 92% 5.03/10.66; (1.5, 0.3) 92% 5.12/10.86.
  More cortex raises rest steeply and does not bring actions; more go helps slowly. Sweeping is done (time box).
- Homeostasis smoke (full trials) ran end to end: gains 1.00 -> 1.22, files saved. run_task kill-and-resume test:
  killed after trial 1, resumed from the checkpoint at trial 2 (works).
- Review 13:55: settle fast in mini-trials, nominal case first. Built: Task(itis=...), replay of mini-trials (start of
  a recorded trial), short-cycle targets D1 4.37 / D2 3.40 Hz (same S-A logs, 1000 ms cycle), steps <= 15%, average
  over 4 trials, switch to slow at < 2% per trial. Stopped the 7-case batch (seconds old).
- Running: mini-settle smoke; full-trial settle comparison (settle_full_cmp, gains only) for the 5% check.

## 17 Nov 2026, 13:15: homeostasis and failure mitigation built (reviews 00:55, 01:00)
- Tagged the S-A pass: pass-SA-16nov (fe98935).
- plasticity.HomeostaticScaling (README 22): targets D1 3.5 / D2 3.0 Hz from the S-A pass (3 seeds 3.42-3.63 /
  2.97-3.14, whole-trial means estimated from window and rest rates). Bench: --homeo on, --homeo-settle, --homeo-g0
  (settled gains saved as <name>_gains.npz). First smoke (tc-1.0 replay): gains rose 1.00 -> 1.24 / 1.25 over 3 settle
  trials, cells' running rate 1.4 -> 1.7 Hz toward 3.5 / 3.0 (cut by my 15-min timeout; re-running to the end).
  ~250 s per trial on the loaded Mac: settling 20-40 trials is 1.5-3 h per session -> consider cue-only mini-trials.
- Failure mitigation: run_task per-trial checkpoint + --resume, early warning at 20 / 40, --homeo; runguard.py
  manifest + refusal (run_task, bench drivers); smoke_then_run.sh (dry-run checked); watch_run.sh (stall -> kill ->
  resume once -> give up: checked with a fake stalling command). Still to do: --resume in bench learning mode; a
  real kill-and-resume test of run_task (needs free cores, after the sweep).
- Fallback if homeostasis fails acceptance: WAITING with the full sweep table (time box reached: share sweep,
  ctx/go sweeps on two recordings, FS, tc 1.0).

## 17 Nov 2026, 12:40: state for the next session (Claude Code restarting to update)
- Sensory share 2/3 (bench --sens-share 4), base full replay, c = 0, no action / rest D1 / D2:
  (0.875, 0.2) 100% 1.36/1.62; (1.0, 0.2) 100% 1.95/2.80; (1.0, 0.3) 92% 2.04/2.92; (1.25, 0.2) 95% 3.32/6.14 -> worse
  than without the share (the share moves synapses from motor/prefrontal, which carry most of the response drive).
- tc 1.0 full-brain recording (rec_full_tc1.npz, saved 16 Nov 23:51), its in-brain gate: no action 12/16, rest D1 / D2
  1.08 / 1.32 Hz (OK), winner D1 3.9 Hz -> FAIL. Learned-weights probe at tc 1.0 (earlier): motor follows 5/7 (71%).
- LOST TIME: the watcher meant to start the tc-1.0 sweep when that recording saved was killed overnight; the cores
  sat idle from 23:51 to 12:40. Launched now with nohup (survives restarts): ctx 1.0 / 1.25 / 1.5 x go 0.2 / 0.3, and
  (0.75, 0.4), (0.75, 0.5), all on rec_full_tc1.npz, c = 0, 40 trials -> brain/results/bench_psychometric_rt_*.txt.
- Next: read those 8 results. A point with no action < 15% and rest < 2 goes to c = 0.4 / 0.8 and the robustness
  batch (--cortex-gain 0.85 / 1.15); then in-brain 16 trials with the point written into the model; then S-D.
  If none passes: STATUS WAITING with the sweep table (review 23:35): the gate likely needs a mechanism that holds its
  own operating point (homeostatic gain on the MSNs' cortical input).
- Also from /doctor (17 Nov): permissions.defaultMode = auto set in ~/.claude/settings.json (approved).

## 16 Nov 2026, 23:50: tc 1.0 in the brain (learned weights imposed, 16 trials) and review 23:35
- Rest D1 / D2 1.33 / 1.38 Hz (OK: tc 1.0 removes the rest excess), but winner D1 6.8 Hz, no action 9/16.
  The striatum picks the right channel on most trials (B: D1 2 / 8-10, GPi ch2 55 -> 38-40), but that GPi dip does
  not release the relay half enough: motor follows the striatal winner on 5/7 acted trials (71%, >= 75% needed),
  L5 half ratio mean 1.09 (>= 1.15 on 5/16). Not a clean striatal decision, so tc 1.5 is not the indicated test yet.
- Review 23:35: add the sensory share (2/3 of each action-channel MSN's cortical fan-in from sensory L5: bench
  --sens-share 4) and a robustness batch (85% / 115% input) for the chosen point; WAITING if nothing passes.
- Running: share 4 on the base replay at (0.875, 0.2), (1.0, 0.2), (1.25, 0.2), (1.0, 0.3); on the tc-1.0 recording
  (saving ~00:05) ctx 1.0 / 1.25 / 1.5 x go 0.2 / 0.3.

## 16 Nov 2026, 22:30: gate re-pick on the base full-brain replay, c = 0: no point passes
- none / rest D1 / D2: (0.75, 0.3) 82% 1.61/1.85; (0.75, 0.4) 60% 1.66/1.93; (0.75, 0.5) 52% 1.73/2.00;
  (0.875, 0.3) 72% 2.37/3.10; (0.875, 0.4) 62% 2.43/3.20; (1.0, 0.3) 88% 3.04/4.53; cortex->FS x6 100% 0.60/0.47.
  More go helps slowly; more cortex raises rest and with it lateral inhibition before the cue (worse).
- Review 21:30: choose on the whole list, try cortex -> MSN 1.0-1.5 on the tc-1.0 recording, and check in the brain
  that motor cortex follows the striatal winner at tc 1.0 (else tc 1.5).
- Now: in-brain probe, full brain, tc 1.0, learned weights imposed, 16 trials: motor-follow and L5 half ratio
  (new probe_decision readout). tc-1.0 recording at 40% (done ~00:30), then the cortical-side sweep on its replay.

## 16 Nov 2026, 21:05: replay screening (c = 0, 40 trials each; no action / rest D1 / D2)
- Full-brain replay: baseline 98% none, rest 2.29 / 2.99 (reproduces the brain: 2.1 / 2.8; the replay is valid);
  all four cortical surrogates 90% none, rest 0.24 / 0.19; motor surrogate 95%, 1.44 / 1.71; prefrontal surrogate
  100%, 1.76 / 2.20. -> synchrony makes the rest activity; it is not why the gate fails: with Poisson-like input at
  the brain's rates the winner is still too weak (the bench assumed motor L5 11.1 Hz; the brain gives ~7).
- Reduced-loop replay (recorded, then stopped per review 19:45): baseline 90% none, rest 0.36 / 0.24; surrogates
  all 15% none (but action 1 82%: biased), motor surrogate 80% none; cortex->FS x6 100% none (feedforward
  inhibition removes the winner too).
- Review 19:45: S-B no longer required; everything at the full brain.
- Now: gate re-pick on the full replay at c = 0: (ctx, go) = (0.875, 0.3), (0.875, 0.4), (0.75, 0.3), (0.75, 0.4),
  (1.0, 0.3), (0.75, 0.5) (go cue is Poisson-like and quiet at rest: margin at the cue without rest activity;
  lower ctx damps the rest volleys). Beside it: full-brain recording with motor thalamocortical 1.0 (fix (a)).
  Full-brain cortex->FS x6 still running.

## 16 Nov 2026, 19:35: reduced-loop recording (16 trials, no learning): in-brain gate FAIL, differently
- no action 6/16, premature 0, rest D1 0.60 / D2 0.44 Hz (OK), winner D1 9.7 Hz (< 15) -> FAIL.
- Rest drive onto D1: motor L5 0.213 (5.3 Hz, Fano 5.3; bench 11.1 Hz), sensory 0.219 (5.5, Fano 7.6), go patch 0.100
  (3.9 Hz); D1->D1 0.046. The reduced loop is quiet at rest; its problem is a weak winner (motor L5 at half the bench's
  rate). The full brain's is rest activity from volleys. Replay screening on both decides.

## 16 Nov 2026, 19:30: recordings, pass-at-80 rule, replay screening started
- Path bug: probe_decision --record wrote relative to brain/ (the scripts chdir); the reduced recording (17:40) was
  lost at its save; fixed (paths from the repo root), reduced recording restarted 18:33. The full recording was
  saved through a stand-in directory: brain/results/diag/rec_full_base.npz (in-brain gate FAIL, as at 15:20).
- Review 17:50 / 17:55: S-B and S-D side by side once a fix passes; learning runs may pass at trial 80.
  Implemented: world.Task.run_verdict (pass80 / pass120 / fail, exact), used by run_task.py and the bench;
  checked on synthetic hit sequences. README item 21.
- Replay screening, full-brain recording, c = 0, 40 trials, 1 thread each: baseline, all four cortical surrogates,
  motor surrogate, prefrontal surrogate, cortex->FS x6.

## 16 Nov 2026, 17:55: review 17:40 applied (replay bench is the judge; surrogate test; FS feedforward inhibition)
- Full brain with tc 1.0 + cb 0.5: motor L5 Fano 3.2; still prefrontal 15.0, association 8.5, sensory 6.6; thalamus:
  sensory relay 2.1, motor relay 10.1 (0.7 Hz), mediodorsal 9.4, reticular 8.8; deep nuclei 5.8; D1 1.69 Fano 40.
- Built: bench --surrogate (per cell, spike count per epoch kept, times redrawn; motor / prefrontal / association /
  sensory / relay / all), --fs-w and --fs-msn (basal_ganglia.build gains fs_msn_w, default 0.002 = unchanged);
  replay drops sources the recording lacks, so a reduced-loop replay wires the same pathways as the reduced brain.
  probe_decision --modules reduced.
- Recording now: full brain (rec_full_base.npz, since 17:25) and reduced loop (rec_reduced_base.npz, since 17:40),
  16 trials each, no learning (= in-brain gate acceptance at the current settings).

## 16 Nov 2026, 17:30: S-B FAIL (stopped at trial 80, fail certain)
- 4 correct of trials 61-80 (first half 22/60); winner D1 8-11 Hz; weights: ch1 A-B +0.79, ch2 B-A -0.66; dopamine alive.
- S-B branch: "the striatal winner right on >= 75% of acted trials but motor disagrees" does not apply (the striatal
  winner itself is weak and biased); "no action > 25% with a weak striatal winner -> more gate margin" matches the
  symptom, but the probes give the cause: synchronous cortical input (review 15:35), so the work is the synchrony
  fix, then bench-with-replay gate acceptance -> in-brain gate acceptance -> S-B again (review's order).
- README item 20.

## 16 Nov 2026, 17:25: synchrony, one change at a time (probe_sync.py, 3 s rest, L5 population Fano, 5 ms)
- Full brain without the cerebellum: motor L5 64.5 -> 10.0, motor relay 39 -> 7.7 (the full brain's extra synchrony
  is the cerebellar return to the motor thalamus). Prefrontal L5 stays ~15 (its own source).
- Motor relay -> motor cortex scale 1.0: reduced motor L5 Fano 3.1 (rest D1 0.26 Hz); 0.7: 3.0 (D1 0.15);
  thalamus + motor cortex at 0.7: 2.6. Full brain at 1.0: 19.5 (cerebellum dominates; relay Fano 32.5).
- Cerebellar return (deep nuclei -> motor thalamus) x0.5, full brain: motor L5 8.8, but motor relay 7.0 -> 1.1 Hz
  (it is the relay's main drive) and deep nuclei themselves Fano 7.0 (24 Hz): the volleys start in the cerebellum.
- Other striatal inputs stay synchronous in every set: prefrontal ~16, association ~11-13, sensory ~6-8 (sensory
  even in the reduced loop): a thalamocortical / thalamic common factor? Next: all thalamic pops, tc 1.0 + cb 0.5.

## 16 Nov 2026, 16:25: review 15:35 applied; where the synchrony starts
- S-B at trial 60: weights A1 1.37 / A2 1.24 / B1 0.56 / B2 0.56 (A1-A2 +0.13, B2-B1 0.00), winner D1 9.9 Hz,
  right/wrong/none 22/16/22. The review's cut rule needs both contrasts < 0.1: not met (A1-A2 0.13), so S-B runs on
  under the exact early-stop rule (fail-certain expected near trial 85).
- probe_sync.py, L5 population Fano (5 ms, rest; 1 = Poisson): motor cortex alone 1.8; + thalamus 9.1 (relay 4.8);
  + BG loop 9.7 (D1 43); reduced 10.8 (D1 35); full 64.5 (relay 39, D1 60; prefrontal 14.7, association 11.0).
- One change at a time (thalamus + motor cortex): motor relay -> motor cortex scale 2.0 -> 1.0: Fano 9.1 -> 4.0
  (L5 6.4 -> 5.1 Hz); g_compete 2.0 -> 0: 13.7 (worse: the competition damps synchrony). Full brain without the
  cerebellum: running; then tc 1.0 in reduced + full, tc 0.7.
- Bench replay mode built (probe_decision --record, bench --replay), trial mapping checked on synthetic data; the
  baseline full-brain recording (16 trials) starts the moment S-B ends.

## 16 Nov 2026, 15:30: S-D prep probe result (full brain, 16 trials, no learning): in-brain gate FAIL
- no action 11/16, premature 0, rest D1 2.12 / D2 2.77 Hz (action channels), winner D1 6.0 Hz -> FAIL.
- Rest drive onto D1 (uS*Hz): motor L5 0.208 (pre 7.3 Hz, bench 11.1), prefrontal 0.189 (6.9 / 7.4), sensory 0.154
  (5.5 / 5.2), go-cue relay patch 0.065 (2.6 / 0): the mean drive is at or below the bench's (bench ~0.67 vs 0.62).
- But the inputs are synchronous: population Fano factor (5 ms bins, 1 = Poisson as in the bench): motor L5 39,
  prefrontal L5 17, sensory L5 5.9, go patch 1.1; D1 itself 51 (lateral inhibition 0.41 at rest).
  -> the striatum is driven between trials by cortical volleys, not by a higher mean rate. Not the go patch.
- S-B so far (39 trials): 15 correct, many no action, B trials often to action 1; winner D1 8-11 Hz.
- Next: probe_sync.py (motor alone / + thalamus / + BG loop / reduced / full) to find where the synchrony starts.

## 16 Nov 2026, 13:25: Pace rules / review 13:25 applied: S-B started now
- S-B started 13:21 at 10 threads; it drew only ~440% CPU, so restarted at 13:24 with 5 threads (trial 1, no loss)
  and the S-D preparation probe runs on the other 5 (probe_decision, full brain, 16 trials, no learning).
- probe_decision now prints (S-D prep): rest-window drive onto action-channel D1 and D2 by source (E and I), the
  sources' resting rates against the bench's inputs, each source's synchrony (Fano factor, 5 ms bins), and the
  in-brain gate acceptance (no action < 15%, premature 0, rest D1/D2 < 2 Hz, winner D1 >= 15 Hz).

## 16 Nov 2026, 11:00: powered corpus-callosum test (S-E, run early): FAIL
- 3 seeds x 10 s (149 min): mean L/R L2/3 cross-correlation within +-10 ms, with 0.006 / -0.003 / -0.024
  (mean -0.007), without -0.047 / -0.005 / -0.012 (mean -0.021); difference +0.014, SE 0.020 (0.7 SE). No coupling.
- Likely cause: callosal input to L2/3 is 6 synapses x 0.0006 uS (delay 6-10 ms) from sensory L2/3 that now fires
  3.2 Hz (11.3 before the Step A surround inhibition): about a third of the drive it was set for. All populations
  in range (so S-C's L2/3 fallback does not apply).
- Left for S-E (fix inside the cortex module: callosal weight / fan-in; must keep the cortex region tests and a
  short stage-5 check passing). Not changed now.

## 16 Nov 2026, 08:35: S-D preparation (probes only, no model change)
- Full one-sided brain, 4 trials with learning: ~3.9 min per trial (120 trials ~8 h); 2/4 correct, 2 no action;
  winner D1 2-10 Hz, GPi 46-59 (reduced loop: D1 10-15, GPi 32-35).
- probe_decision, 8 trials, no learning: 7 no action, 1 wrong. Drive onto D1 in the response window (uS*Hz),
  full brain vs bench P1: thalamostriatal 1.70 vs 1.70, motor L5 0.15 vs 0.31, prefrontal L5 0.19 vs 0.20,
  sensory L5 0.17 vs 0.16; D1->D1 inhibition ~1.0 against 2.2 excitation. Rest D1 / D2 3.5 / 3.7 Hz in the brain
  (bench 0.56 / 0.38), D1 before the cue 1-5 Hz: the brain's striatum is active between trials, so lateral
  inhibition is engaged before the cue and the race stays flat. Input for S-D's one attempt, if needed.
- S-E's powered callosum test implemented (loops.py, t_callosum_powered: 3 seeds x 10 s, mean cross-correlation
  within +-10 ms, with > without by >= 3 SE of the paired difference, with < 0.6); running now (needs no S-B result).

## 16 Nov 2026, 07:40: S-C PASS (2 s full brain, both sides, scale 1.0)
- 11460 cells ran 2 s in 11 min; every population in its range. Cortex L2/3 (sensory/assoc/prefrontal/motor)
  L 3.0 / 15.5 / 13.5 / 11.7 Hz, R 3.0 / 15.5 / 13.6 / 12.6; GPi 58 / 56 Hz. The L2/3 fallback is not needed.
- The stability test's drift rule (built for 10 s) flagged L striatal FS 0.8 -> 0.2 Hz between 500 ms thirds: a
  sub-1 Hz population over 500 ms windows, counting noise at 2 s; the 10 s stability run in S-E checks it properly.

## 16 Nov 2026, 07:25: S-B probe (reduced loop, 4 trials, learning on, 10 threads)
- 2573 cells, 5 regions, 21 pathways; ~2.2 min per trial -> 120 trials ~4.5 h: starts this evening, alone (PLAN rule).
- Trials 1-3 correct (A: D1 10-15 / 2-5 Hz, GPi 32-35 / 42-56, relay 2.8-4.0 / 0.8-1.2, motor 5.1-6.4 / 3.9-4.3),
  trial 4 (B) no action (motor 4.9 / 4.6). Dopamine alive (4.4 Hz). Decision works; the motor contrast is modest.
- S-C (2 s full brain, all populations vs range) run meanwhile, as a daytime probe.

## 16 Nov 2026, 07:15: S-B pre-checks; NEURON crash in the basal_ganglia region test, fixed in the runner
- msn, sensory_cortex, basal_ganglia-thalamus PASS with the new settings.
- basal_ganglia region test: segfault (EXC_BAD_ACCESS in NetCvode::deliver_events on a worker thread) twice, both in
  its 4th test (dopamine loss), first 3 PASS; on 15 Nov the same test hung (deadlock). The dopamine test alone
  passed 3/3 (10 threads x2, 1 thread). So the fault follows earlier builds in the same process, not the model
  (the region test uses its own generated input; none of today's settings reach it).
- Fix (runner only, run_region.py): gc.collect() before each test build, so earlier builds' NEURON objects are freed
  between runs. basal_ganglia then PASS twice (4/4). Long runs build once and are not exposed to this pattern.

## 16 Nov 2026, 06:10: S-A PASS (learning at P1 with rule (ii))
- Second half right, 3 seeds: (i) 87 / 70 / 68% FAIL (seed 3 fail certain at 110; others stopped);
  (ii) 87 / 79 / 96% PASS (pass certain at 112 / 117 / 107).
- D2 window rate per block: (i) 5.2-8.7 Hz, (ii) 5.3-6.5 Hz; mean D2 w/w0 per channel ~1.0 in both.
- Written into the model: basal_ganglia.CTX_MSN_SCALE 0.875, plasticity.A_COV 0.08, world.NONE_FEEDBACK False.
  test_plasticity.py PASS.
- run_task.py: --modules reduced|full|list, --scale (default 1.0), exact early stop (pass also needs second half >
  first half, the stage-5 criterion).

## 16 Nov 2026, 02:20: gate acceptance (psychometric, ITI 600, measured input, 40 trials per c)
- P1 (ctx 0.875 / go 0.2): PASS. premature 0% at every c; c=0 action 1/2 35% / 52%, none 12%; c=0.4 right 88%;
  c=0.8 right 100%; rest D1 0.66, D2 0.76 Hz. (c=0 channel 1 sits on the 35% edge.)
- P2 (ctx 1.0 / go 0.25): FAIL on two: c=0 none 25% (< 15 needed), rest D2 2.65 Hz (< 2). Otherwise premature 0%,
  c=0 38% / 38%, c=0.4 92%, c=0.8 98%.
- So learning runs on P1 only (review: "on the point(s) that pass step 1"): rule (i) and (ii), 3 seeds, 6 x 1 thread
  (same thread count for both: results depend on it). P2 + rule (ii) not run.
- brain/results/bench_psychometric_P1.txt, bench_psychometric_P2.txt.

## 16 Nov 2026, 00:15: core split measured (PLAN, Using the Mac)
- Same work (10 bench sessions x 3 trials, scale 1.0): 10 x 1 thread 567 s, 5 x 2 569 s, 2 x 5 639 s.
  Throughput 0.054 / 0.054 / 0.049 trials/s. Rule from here: one process per session, 10/n threads each (<= 10 cores).
- At scale 1.0 a bench trial takes ~184 s with 10 sessions running: a 40-trial batch ~2 h, a 120-trial learning batch ~6 h.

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
