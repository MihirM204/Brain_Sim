# brain/ — the whole-brain model

## Version 1.0 (final, 20 Nov 2026)

**This repository is frozen at v1.0. Version 2 is developed in `brain-sim-v2`.**

What the model is:
- A whole-brain spiking model in NEURON 9 (Python), built divide and conquer: 22 multi-compartment cell types, nine region
  modules, the loops between them, then the whole brain (about 11,000 cells at scale 1.0; both hemispheres and the brainstem).
- Every cell, region, loop and whole-brain behaviour has a PASS/FAIL test with its expected range printed.
- Stage 5: the one-sided brain (5794 cells) learns a two-choice task (stimulus A -> action 1, B -> action 2) from reward,
  through dopamine and a three-factor corticostriatal learning rule.
- All verdicts below are at scale 1.0 on tag `v1.0` (model files identical to `v1-18nov`).

| Stage | Test | Verdict | Note |
|---|---|---|---|
| 1 cells | 22 cell types | 22 of 22 PASS | dt 0.025 (also PASS at 0.05) |
| 2 regions | 9 region modules | 9 of 9 PASS | dt 0.025 |
| 3 loops | 7 loops | 6 of 7 PASS | corpus callosum FAIL on main (powered, 3 seeds x 10 s: with - without +0.014, 0.7 SE, needs 3). It passes only on branch `fix-onesided` (+0.089, 27 SE): there the one-sided brain is built without its same-side callosal loop and the sensory callosal gain is 8, which changes the stage-5 brain, so it is not in v1.0 |
| 4 whole brain | stability (10 s, both sides) | PASS | every population in range, no drift |
| 4 whole brain | regional signatures | PASS | |
| 4 whole brain | Parkinson (dopamine loss) | PASS | D2 3.7 -> 37.9 Hz, GPi 52 -> 80 Hz |
| 4 whole brain | sleep (powered, 3 seeds) | PASS | relay spindle-band power x1.76 (needs x1.5), SE of the log ratio 0.078 |
| 4 whole brain | acetylcholine (powered, 5 seeds) | FAIL | CA1 theta x1.20 (needs x1.3): x1.11, 1.21, 1.62, 0.73, 1.43 |
| 5 behaviour | learning, seed 1 | PASS at trial 77 | 31 correct in trials 41-77 vs 30 in 1-40; weight test PASS |
| 5 behaviour | learning, seed 2 | PASS at trial 79 | 30 correct in 41-79 vs 24 in 1-40; weight test PASS |
| 5 behaviour | learning, seed 3 | FAIL by one trial per window | 29 of 41-80 (needs 30); 44 of 61-120 (needs 45); weight test PASS |
| 5 behaviour | learned brain at dt 0.025 | 12 of 16 correct | the same weights gave 16 of 16 at dt 0.05 |

Known limitations, in plain words:
- The decision is read out from motor cortex layer 5 (winner / loser half >= 1.15). That ratio averages about 1.4 with a
  trial-to-trial spread wide enough that 10-20% of trials end with no action, even when the striatum has chosen correctly
  (98% of acted trials correct after learning). Eleven different gain changes left the ratio at 1.35-1.53: the relay's
  differential message is only about a sixth of layer 5's total drive. This is what holds seed 3 under 75%.
- The cortex outside the sensory area, and the cerebellar output, fire in synchronous volleys (pairwise correlation about
  0.3-0.4, at every scale tried), which is where that spread comes from.
- Cortical cells' membrane time constants are 2-8 ms against 10-40 ms measured.
- The one-sided stage-5 brain connects each area's callosal pathway back to the same side (an extra loop).
- The value estimate behind the prediction error is computed in Python; reward reaches the dopamine cells as an injected
  current; only corticostriatal synapses learn. Stage 5 runs at dt 0.05.

How to run each stage (from the repo root, after `source ~/neuro-env/bin/activate` and, once,
`cd brain && nrnivmodl mod && cd ..`):

    python brain/run_all.py --scale 1.0                       # stages 1-3: cells, regions, loops in one table
    python brain/run_cell.py <cell> | --all                   # stage 1
    python brain/run_region.py <region> | --all               # stage 2
    python brain/run_loop.py --test all                       # stage 3
    BRAIN_SCALE=1.0 python brain/run_brain.py --test all      # stage 4 (add --powered for the powered sleep / acetylcholine tests)
    python brain/run_task.py --dt 0.05 --modules full --trials 120 --seed 1   # stage 5 (one learning run, several hours)

How to open the viewer: in one terminal `python brain/live_view.py` (a page opens at http://127.0.0.1:8765), then run any
of the commands above in another; the page draws the running cells inside a 3D brain surface. The whole recording of a
learned stage-5 run (every frame, `BRAIN_LIVE_RECORD=replay/sd_learned`) is kept in `brain/results/replay/sd_learned/`.

The sections below are the history of the work (newest results first in "Version 1" and "After Version 1").

---


This folder is the divide-and-conquer brain model described in the design
doc, built in the four phases the doc lays out:

1. **Cell library** (`cells/`): 22 multi-compartment cell types, one for
   each kind of neuron the nine modules need, each with tests that check
   the cell's electrical signature against the physiology literature.
2. **Region modules** (`regions/`): the nine modules, each built from the
   library in the design doc's numbers, driven by generated input, with
   its signature test plus health checks (rates in range, irregular
   timing, no runaway).
3. **Loops** (`connectome.py`, `assembly.py`, `loops.py`): the modules
   joined by the macro connectome, one loop at a time, each with its test.
4. **Whole brain** (`run_brain.py`): both hemispheres plus the midline
   brainstem, the stability run, the regional signatures and the
   neuromodulator manipulations.

## Status (9 Nov 2026)

| phase | result |
|---|---|
| 1 cell library | 22/22 cells pass |
| 2 modules | 9/9 pass their signature tests and health checks |
| 3 loops | 7/7 pass (basal ganglia-thalamus, cortex-thalamus, motor loops crossing the midline, cortex-hippocampus-cortex, corpus callosum, plus the two inside-module loops) |
| 4 whole brain | 10 s stability run PASS: 11,460 cells / 237,200 compartments, every population in range, no drift; signatures at the same time (GPi 61 Hz pacemaking, Purkinje 49 Hz simple + 1 Hz complex spikes, dentate 0.9 Hz with 40% of cells active, cortex L2/3 10-16 Hz with ISI CV 0.55) |
| 5 behaviour | world check PASS (stimulus decodable from sensory L2/3 in 100% of trials, actions produced, dopamine cells alive); the 60-trial learning run is being iterated: see "Phase 5" below |
| 4 neuromodulators | all three PASS: more acetylcholine -> stronger CA1 theta (ratio 3.4 -> 5.8) and a slightly more responsive cortex; silencing noradrenaline + acetylcholine -> relay bursting (0.02 -> 0.46) and spindle-band power x2; silencing dopamine -> D2 cells 2.5 -> 15 Hz, GPi 62 -> 77 Hz and synchronous, motor relay down 10% |

**Scale (12 Nov 2026):** `config.json` now has `"scale": 4.363`, which
gives 50,015 cells (1.04 million compartments; one-sided task brain
25,287). Every fan-in is a fixed k per cell, so per-cell drive does not
change with size. A 2 s whole-brain check at both sizes on the same code
gave matching rates (nearly all within 20%), every population in range at
both, and a drift flag at both (different populations each time: with 2 s
the test's thirds are 500 ms, so start-up settling trips it; the test is
meant for the 10 s run). GPi CV 0.77-0.79 at 11k, 0.80-0.82 at 50k
(limit 0.8). 50k needs ~6 GB and ~23 min per simulated second (11k: ~5
min). Logs: `results/11k_now_*` and `results/50k_*`. The full 10 s
stability run at 50k then **passed** (13 Nov 2026, 3 h 47 min): every
population in range, no drift, all signatures (GPi 56 Hz CV 0.79-0.80,
Purkinje 46-47 Hz + 0.9-1.0 Hz complex, dentate 0.8-0.9 Hz with 35-37%
active, cortex L2/3 11-16 Hz CV 0.54-0.55); log `results/50k_10s_*`.
Set scale back to 1.0 for fast iteration.

Measured on a 10-core M-series Mac: a module takes 1-3 min per simulated
second alone; the whole brain about 5-6 min per simulated second (10 s in
about an hour when the machine stays awake - use `caffeinate -i`).

## Version 1 (18 Nov 2026)

Finish line of PLAN: stages 1-5 at scale 1.0 (about 11,000 cells; stage 5 uses the one-sided brain, 5794 cells), same
code. Every test of stages 1-4 was run on the final setting; no criterion was changed and no failing test is called
passing. **Result: stages 1-2 pass in full; stage 3 6 of 7 loops (corpus callosum fails); stage 4 3 of 5 (acetylcholine
and sleep fail); stage 5 passes on 2 of 3 seeds (seed 3 fails by one trial in each window).** Tag `v1-18nov`.

| Stage | Test | Verdict | dt (ms) | Numbers / note |
|---|---|---|---|---|
| 1 cells | 22 cell types | 22 PASS | 0.025 | also PASS at 0.05 |
| 2 regions | 9 regions | 9 PASS | 0.025 | basal_ganglia, sensory_cortex re-run on the S-D setting: PASS |
| 3 loops | olive-cerebellum, thalamus-reticular, basal_ganglia-thalamus, cortex-thalamus, motor-loops, cortex-hippocampus | 6 PASS | 0.025 | cortex-thalamus scored over the thalamus-fed columns (item 19) |
| 3 loops | corpus callosum (powered: 3 seeds x 10 s) | FAIL | 0.025 | with - without +0.014, SE 0.020 (0.7 SE, needs 3); open item |
| 4 brain | stability (10 s, both sides) | PASS | 0.025 | every population in range |
| 4 brain | regional signatures | PASS | 0.025 | |
| 4 brain | Parkinson | PASS | 0.025 | dopamine 0.00, D2 3.7 -> 37.9 Hz, GPi 52 -> 80, motor relay 4.4 -> 3.8 |
| 4 brain | acetylcholine (single seed; re-powered over 5 seeds below: FAIL) | FAIL | 0.05 | stimulus re-calibrated (0.12 nA, level 1.35 = verified level); CA1 theta 4.5 -> 4.3 (needs x1.3); open item |
| 4 brain | sleep (single seed; see re-powered below: PASS) | FAIL | 0.05 | stimulus re-calibrated (-0.20 nA, level 0.04); spindle-band power x1.47 (needs x1.5); open item |
| 5 behaviour | S-D seed 1 (full one-sided brain, naive) | PASS at trial 77 | 0.05 | 80-trial criterion: 31 of 41-77 correct vs 30 of 1-40; weight test PASS; dopamine 4.5 Hz |
| 5 behaviour | learned brain, 16 trials, dt 0.025 | holds, weaker | 0.025 | 12 of 16 correct (acted 13: 12 correct, 1 wrong; no action 3); at dt 0.05 the same weights gave 16 of 16. The probe's own gate lines are out at 0.025 (no action 19% against < 15%; resting D1 2.88 Hz against < 2) |
| 5 behaviour | S-D seed 2 (naive) | PASS at trial 79 | 0.05 | 80-trial criterion: trials 1-40 24 correct / 4 wrong / 12 none; 41-79 30 / 5 / 4; weight test PASS (ch1 A-B +1.54, ch2 B-A +1.64); dopamine 4.5 Hz |
| 5 behaviour | S-D seed 3 (naive) | FAIL (by one trial in each window) | 0.05 | trials 1-40 28 correct / 7 wrong / 5 none; 41-80 29 / 3 / 8 (needs 30 and > 28); 61-120 44 of 60 (needs 45 and > 43); weight test PASS (ch1 A-B +2.18, ch2 B-A +1.91); dopamine 4.5 Hz. Accuracy flat at ~72-73% from the first block, held under 75% by ~15% no-action trials |

**Acetylcholine and sleep re-powered (19 Nov 2026).** A seed scatter (N7) showed the single-seed tests could not decide:
the last "passing" commit (38c62c0, 10 Nov) failed acetylcholine on two seeds of three and sleep on one, and HEAD passed
acetylcholine on one seed and sleep on all. So the 18 Nov FAILs above, and the 7 Nov PASSes, were single draws. The
tests were re-powered as the corpus-callosum test was, with the thresholds unchanged: brain seeds 1-3, 10 s runs with the
stimulus from 5 s (scatter at 2 s halves: SD of the log ratio 0.25, so 3 x 5 s gives SE about 10%), verdict from the
means over seeds. The single-seed tests stay runnable as quick checks, not verdicts (`run_brain --test X --powered`).
| test (powered, dt 0.05, HEAD) | per seed | mean | verdict | SE of log ratio |
|---|---|---|---|---|
| acetylcholine: CA1 theta ratio up >= 1.3x, level > 1.3, cortex not lower | x1.11, x1.21, x1.62, x0.73, x1.43; levels 1.35-1.38 | 11.51 -> 13.85 (x1.20); cortex 9.32 -> 10.39 Hz | FAIL over seeds 1-5 (SE of the log ratio 0.136; seed 4 lowers theta). The three-seed x1.30 was at the line by chance; the effect of acetylcholine on CA1 theta is real in 4 of 5 seeds but about x1.2 on average, under the threshold, which is unchanged. Stays an open item |
| sleep: spindle power >= 1.5x or synchrony >= 1.2x, bursts up, level < 0.5 | x1.67, x2.07, x1.61; levels 0.057, 0.055, 0.064 | 1.27 -> 2.23 (x1.76); bursts 0.01 -> 0.54 | PASS | 0.078 |
(The theta ratio's scale depends on the window length: 11-17 in 5 s halves against 4-6 in 2 s halves; the test compares
the two halves of the same run.)

Stage 5 passes under the two-chance rule (pass at trial 80, else 120; item 21), slightly more lenient than the single
120-trial criterion. Parkinson, acetylcholine and sleep were run before the (reverted) callosal change; the model they ran
is the final one.

What made stage 5 pass (items 22-26): the full brain's non-motor striatal channel held both action channels down, so the
motor and non-motor loops were made separate circuits (PARALLEL_LOOPS); the action channels then tied until D1 -> D1
lateral inhibition x4 gave the competition a loop gain above 1 (clean winners 20/0 Hz); go cue x0.3 lifted the winner to
~19 Hz; and with the learned weights, motor thalamocortical gain 2.0 let motor cortex carry the striatal choice.

Simplifications (as before): the value estimate behind the prediction error is computed in Python; reward reaches the
dopamine cells as an injected current; only corticostriatal synapses learn; in the one-sided brain the cross-hemisphere
(callosal) pathways connect each cortical area's layer 2/3 to itself (6600 synapses): an extra same-side loop that the
two-sided brain does not have; probes and stage-5 runs use dt 0.05 (every
cell, region and loop test passed at 0.05; the tests' verdicts above are at 0.025 unless marked); one hemisphere for stage 5.

Open items: (1) corpus callosum: no coupling, because sensory L2/3 fires ~3 Hz since the surround inhibition; a callosal
gain of 8 coupled the hemispheres (0.090 vs -0.004, one seed) but the one-sided stage-5 brain has 6600 callosal synapses
(same-side), so it was reverted to keep stage 5 unchanged; (2) acetylcholine: at the verified level the CA1 theta response
is absent (a real loss of the hippocampal response since 10 Nov, not a stimulus matter); (3) sleep: spindle-band power
x1.47 against x1.5, the waking relay carries more spindle-band power than on 7 Nov; (4) the in-brain gate leaves 15-25%
no-action trials before learning (resting D1 / D2 around 2-3 Hz in the learned state), and ~15% after learning in seed 3,
which is what keeps that seed under 75%; (5) the same-side callosal loop of the one-sided brain (see simplifications):
removing it needs a fresh S-D. First items after v1 (review 15:58): the one-sided build without that loop, the
acetylcholine theta loss, the sleep spindle ratio, the no-action rate at dt 0.025.

## After Version 1: what the diagnosis found (19-20 Nov 2026)

Phase 2 changed no model file on main; everything below was measured with run options, diag scripts and branches.
Tables: `brain/results/diag/` (N3_dprime.txt, N3ef_summary.txt, P1_summary.txt, P3_summary.txt, K1_summary.txt, B_bench.txt,
N9_volleys.txt, N10_synchrony.txt, N11_scale.txt, N12_async.txt, N13_cerebellum.txt); the day-by-day log is CHECKPOINT.md.

- **Single-seed whole-brain tests could not decide (N7).** Re-powered over brain seeds, 10 s each: sleep PASS (relay spindle
  power x1.76, SE 0.078); acetylcholine FAIL (CA1 theta x1.20 over seeds 1-5: 1.11, 1.21, 1.62, 0.73, 1.43; needs 1.3).
- **The corpus callosum passes on branch `fix-onesided`** (+0.089 cross-correlation, 27 SE; one-sided brain built without
  the same-side callosal loop, sensory callosal gain 8). Unmerged: it changes the stage-5 brain (one-sided striatum at rest
  +16%).
- **No-action trials are the chance tail of the motor read-out.** log(winner / loser motor L5 half) has a mean ratio of about
  1.4 and an SD of 0.14 (naive weights) to 0.20 (learned weights), against the 1.15 line (1.0-1.35 SD away; 2.2 needed).
  Counting noise alone would be 0.10 (85 cells per half). The striatum itself had learned (98% of acted trials correct).
- **No single gain moves the ratio.** Learned seed-3 weights, 32 trials each (naive weights for the last pair):

  | probe | change | ratio | SD of log | distance (SD) |
  |---|---|---|---|---|
  | N3a | baseline | 1.42 | 0.18 | 1.18 |
  | N3b | D1 -> GPi x2 (deeper pallidal pause) | 1.53 | 0.21 | 1.37 |
  | N3c | relay -> motor cortex 3.0 (from 2.0) | 1.42 | 0.18 | 1.19 |
  | N3d | deep nuclei -> relay x1.5 | 1.35 | 0.21 | 0.77 |
  | N3e / N3f | motor competition 4 / 8 (from 2) | 1.38 / 1.42 | 0.22 / 0.32 | 0.85 / 0.66 |
  | P1 | GPi -> relay x2 and deep nuclei -> relay x2 | 1.53 | 0.28 | 1.03 |
  | P3 | deep nuclei -> relay x0.5 | 1.05 | 0.15 | -0.57 (relay silenced, 0.9 Hz) |
  | naive base / k1 | surround 4 in association, prefrontal, motor | 1.40 / 1.37 | 0.14 / 0.17 | 1.35 / 1.04 |

  The ratio of motor L5 is the ratio of its total excitatory drive, and the relay's differential part is about a sixth of
  it (0.145 - 0.051 against ~0.6 uS*Hz); a gain that raises the signal raises the shared drive and the noise with it.
  In a bench of motor cortex alone (no volleys, spread 0.12-0.13) the same cortex clears the line once the relay message
  is doubled (relay -> cortex x2: ratio 1.68, 2.8 SD): the loops of the whole brain undo that.
- **Motor cortex follows the relay; the relay's variation is common volleys.** Over 270 learned trials, motor difference =
  0.73 x relay difference (R2 0.63). The relay halves rise and fall together (r 0.76; CV of the summed rate 0.42-0.49
  against 0.07 from counting). Pairwise 50 ms spike-count correlation in the motor loop is about 0.3 at scale 1, 2 and 4
  (N11): not a finite-size effect.
- **Two sources of that correlation.** (1) The non-sensory cortex's fast, synchronous state: the sensory area's surround
  setting cures it in association and prefrontal cortex (L2/3 pairwise r 0.25 / 0.29 -> 0.08 / 0.06, L2/3 rate 14 -> 4 Hz;
  N12), but layer 5 divides its whole input, so the read-out does not gain (k1 row above). (2) The cerebellar output: the
  deep nuclei stay at pairwise r ~0.4 under every cortical setting; their synchrony is made in the cerebellar cortex
  (Purkinje cells pausing together; N9, N9b), with 16 deep cells each hearing 8 of 24 Purkinje cells and 48 pontine cells
  feeding the whole granule layer. N13 (k1 on, seeds 3 and 1): with the pontine input made asynchronous by k1 (r 0.06 / 0.11) the deep nuclei stay at 0.38-0.47, so the synchrony is made inside the cerebellum; the most correlated population is the 20 Golgi cells (r 0.5-0.7) that inhibit all 1000 granule cells. None of: fewer, stronger Purkinje inputs per deep cell (5 of 24; 40 as intended is impossible with 24 Purkinje cells), 4x the pontine cells, 4x the deep nuclei (mediodorsal relay then out of range), or the first two together brings the deep nuclei or the relay to 0.15.
- **The run_brain "cortex synchrony" number measured a rate.** It is the un-normalised CV of sensory L2/3 alone; its rise
  from 0.7 to 1.3 between 14 and 16 Nov is sensory L2/3 falling from 11.4 to 3.0 Hz (N10). The sleep test now also prints it
  over its counting value.
- **The brain runs in range at scales 2 and 4** (one-sided, 23,176 cells at 4: 4.5 s in 23 min at 10 threads).
- **R0 (realism scorecard, branch `realism`):** 35 of 73 verified targets in range; the cortical cells' membrane time
  constants are 2-8 ms against 10-40 ms measured.

Stage 5 on Version 1 stays at 2 of 3 seeds, with its cause written down above. Version 2 (PLAN.md) takes these as design
requirements: an asynchronous low-rate cortex in every area, an asynchronous cerebellar output, layer 5 split into
striatum-projecting and output cells, cells with measured passive properties, every whole-brain test powered, and the
one-sided brain built without the same-side loop (`fix-onesided` is its first commit).

## Running it on the Mac

```bash
cd ~/brain-sim/brain
nrnivmodl mod              # compiles the ion channels (once, ~30 s)
cd ..
python brain/run_cell.py --all         # phase 1: all 22 cells, ~5 min
python brain/run_cell.py relay         # one cell, with a figure
python brain/run_region.py --all       # phase 2: all nine modules, ~1 h on 10 cores
python brain/run_region.py thalamus    # one module (--threads N, --no-figure)
python brain/run_loop.py --all         # phase 3: the seven loop tests, ~1-2 h
python brain/run_loop.py basal_ganglia-thalamus
python brain/run_brain.py --tstop 2000 # phase 4: a short whole-brain run
python brain/run_brain.py              # the 10 s stability run (about 2 h)
python brain/run_brain.py --test all   # plus acetylcholine, sleep and Parkinson runs
python brain/run_task.py --trials 6 --no-learning   # phase 5: the world works (about 20 min)
python brain/run_task.py --trials 60                # phase 5: learn A->1, B->2 from reward (about 3 h)
```

**Regression command (13 Nov 2026):** `python brain/run_all.py [--quick]
[--scale S]` runs cells, regions and loops (`--quick`: cells + regions),
each in its own process, and prints one PASS/FAIL table with date and
scale (also written to `results/run_all_s<scale>.txt`, child logs in
`results/run_all/`). Run it after every model change.
`--only` takes phases and/or test names: during PLAN Steps 1-3 run
`python brain/run_all.py --scale 1.0 --only msn basal_ganglia
basal_ganglia-thalamus` after each model change, and the full set once
before Step 4. **Baseline 13 Nov 2026, scale 1.0: 37/38 PASS** (cells
22/22, regions 9/9, loops 6/7; corpus_callosum FAIL, see Known caveats),
93 min.
**Scale switch:** `BRAIN_SCALE=1.0` in the environment overrides
`config.json`'s scale (4.363 = 50k cells) for any runner, e.g.
`BRAIN_SCALE=1.0 python brain/run_task.py --trials 6`. Develop at 1.0;
50k is for final confirmation only.

The phase-5 runner shows a live progress bar (trial, phase, score,
dopamine level) and prints one line per trial.

All runners accept `--threads N` (default from `config.json`, 10) and
`--no-figure`. Each prints `[OK ]`/`[OUT]` lines with the measured numbers
and the expected range, a PASS/FAIL summary, and writes a figure and a
text report to `brain/results/` (`<cell>.png`, `region_<name>.png`,
`loop_<name>.png`, `brain_<test>.png` and the matching `.txt`). Exit code
1 if anything fails.

If `nrnivmodl` is not found, activate the environment first
(`source ~/brain-sim/venv/bin/activate` or wherever NEURON lives).

Live viewer (3D). `python brain/live_view.py` opens a page that draws the cells of whatever is running, as it runs,
inside a real brain surface (an averaged human cortex with its folds, the cerebellum and the brainstem; sources
and licences in brain/viewer/ANATOMY-LICENSES.txt). Cortical cells lie under the surface of their own area:
prefrontal, motor (precentral gyrus), sensory (postcentral gyrus), association; the deep nuclei sit inside at
approximate places. Cells are placed by their index, so a cortical column, a basal-ganglia channel and each half of
motor cortex are separate patches; point at a cell to see what it is. Drag to turn, scroll or pinch to zoom,
shift-drag to move; buttons for connections, names, surface, colour by region, slow turning, pause and three
fixed views; the controls follow Apple's Human Interface Guidelines. To keep a whole run for a replay:
`BRAIN_LIVE_RECORD=replay/<name>`.

## Layout

```
brain/
  mod/            ion channels (NMODL): na, kdr (Mainen & Sejnowski);
                  hh2 (Traub, as used by Destexhe); it, it2 (T-type Ca,
                  relay and reticular kinetics); ih; cal (high-threshold
                  Ca); cad (Ca pool); kca (SK); km (M-current); nap
                  (persistent Na); ka (A-type K); kir (inward rectifier);
                  plus the synapses from the earlier stages.
  cells/
    base.py       Cell: builds sections, inserts channels, discretises,
                  keeps point processes alive, exposes synapse targets.
    testing.py    current-clamp harness and feature measures.
    pyramidal.py  shared pyramidal plan (soma, initial segment, apical
                  trunk + tuft, basals) and shared tests.
    <cell>.py     one file per cell type: the model, its tests, and a
                  docstring stating the physiology it reproduces.
  run_cell.py     the phase-1 runner.
  config.json     cell counts per module (per hemisphere), scale, dt, threads, seed.
  regions/
    base.py       Region: populations, wiring (connect / poisson /
                  generated spike trains), *ports*, recording, health
                  checks; simulate() runs any set of regions together.
    brainstem.py  cerebellum.py  thalamus.py  basal_ganglia.py
    hippocampus.py  cortex.py (all four areas)   one module each:
                  build(**opts) -> Region, TESTS, and a docstring with
                  the physiology it reproduces.
  neuromodulators.py  Modulator: a group's firing rate -> a slow level.
  connectome.py   the macro wiring table: every inter-region pathway.
  assembly.py     Brain: builds the left/right copies and the midline
                  brainstem, wires them, feeds unfed ports with stand-ins.
  loops.py        the loop tests.
  run_region.py / run_loop.py / run_brain.py   the runners.
  report.py       shared printing / figures.
  results/        figures and text reports.
```

## How the modules join (ports)

Each region declares its afferent pathways as named **ports**: the
synapses that pathway makes, with the per-synapse strength and fan-in
the region was calibrated with. Run alone, a port is fed with generated
spike trains; in an assembly it is wired to the real source population at
the same strength (times a `scale` in the connectome table, because a
real population fires at a different rate from the generated trains). So
each region is calibrated once and the connectome is one readable table.
Ports no included pathway feeds get generated stand-ins, so any subset of
modules runs as a closed system — that is how the loop tests work.

Neuromodulators are not synapses: the brainstem groups' smoothed firing
rates become levels (1 at rest) that drive knobs in their targets —
dopamine -> `basal_ganglia.set_dopamine` (D1/D2 input gain and D2
excitability), acetylcholine -> `hippocampus.set_acetylcholine` (theta
drive), noradrenaline + acetylcholine -> `thalamus.set_arousal` (relay
depolarisation, reticular inhibition, background input).

## The 22 cells (build order = the design doc's module order)

| module | cell | what it does in the brain | signature reproduced |
|---|---|---|---|
| brainstem | modulator | dopamine / serotonin / noradrenaline / ACh neuron | 3-4 Hz pacemaker, broad spike, sag + rebound |
| brainstem | pontine | relay nucleus (pontine, vestibular, cranial) | one-for-one relay of input spikes |
| cerebellum | granule | parallel-fibre source | coincidence detector: fires to 2+ mossy inputs |
| cerebellum | golgi | granular-layer inhibitor | 7 Hz pacemaker, rate follows drive, sag |
| cerebellum | purkinje | sole cortical output | 35 Hz simple spikes; complex spike + pause to climbing fibre |
| cerebellum | deep_nuclear | cerebellar output | 20 Hz pacemaker; rebound burst after Purkinje inhibition |
| cerebellum | olive | climbing-fibre source | 8.5 Hz rhythm, long AHP, rebound |
| thalamus | relay | thalamocortical cell | tonic mode from -60 mV; 9-spike burst from -79 mV; rebound |
| thalamus | reticular | spindle pacemaker | fast tonic spikes; 7-spike LTS bursts; rebound |
| basal ganglia | msn | striatal projection neuron (D1 / D2) | rest -83 mV, inward rectification, 210 ms ramp delay, shallow f-I |
| basal ganglia | striatal_fs | PV interneuron | 0.3 ms spikes, 100-350 Hz, no adaptation |
| basal ganglia | pallidal | GPe / GPi | 30 / 48 Hz pacemaker, silenced by inhibition |
| basal ganglia | stn | subthalamic cell | 17 Hz pacemaker; 9-spike rebound burst |
| hippocampus | dentate | granule cell | rest -85 mV, sparse strongly-adapting firing |
| hippocampus | ca3 | autoassociative pyramid | burst to a brief pulse + deep AHP; onset burst then slow firing |
| hippocampus | ca1 | output pyramid | regular adapting firing, 10 mV sag |
| cortex | l5_pyramidal | output pyramid (64 compartments) | adapting firing; tuft Ca spike drives a burst |
| cortex | l23_pyramidal | cortico-cortical pyramid | regular adapting firing, sag |
| cortex | l6_pyramidal | corticothalamic pyramid | regular adapting firing |
| cortex | l4_stellate | thalamic-input cell | regular adapting firing |
| cortex | basket | PV interneuron | 0.3 ms spikes, 190-316 Hz, no adaptation |
| cortex | martinotti | SOM interneuron | adapting firing; low-threshold rebound burst |

## Two recipes

Tuning these cells showed that two channel recipes cover almost all of
them:

1. **Mainen Na/K + persistent Na + M-current + high-threshold Ca/SK**:
   pacemakers and regular-spiking cells (brainstem, cerebellum, pallidum,
   dentate, L4, and the pyramidal plan).
2. **Traub Na/K (`hh2`) + T-type Ca at high input resistance**: cells
   whose identity is a low-threshold Ca burst (relay, reticular, STN,
   Martinotti) and class-1 cells that need a shallow spike AHP (MSN,
   fast-spiking interneurons).

Mixing them is what failed: the Mainen channels' deep spike AHP
re-primes any T current and turns a burster into a pacemaker.

## Known caveats

- The olive cell's "subthreshold" oscillation is a train of low-threshold
  Ca spikes; the real one needs gap-junction coupling (cerebellum module).
- The L5 back-propagating spike reaches the tuft at about -34 mV, too weak
  for true coincidence (BAC) firing; a tuft input on its own does fire the
  dendritic Ca spike.
- Spike half-widths run narrow (0.3-0.5 ms) because of the channel
  kinetics at 36 C; the tests accept >= 0.35 ms for pyramids.
- The cortical column's resting state is kept asynchronous by weak
  recurrence and tonically driven basket cells (see the docstring of
  regions/cortex.py). With strong coupling every area locked into a
  23 Hz population rhythm (synchrony index 1.5, spectral peak x25); it
  is now a weak residual (0.6, x4). Cells fire irregularly (ISI CV 0.5).
- Relay cells are quiet by themselves: awake firing (about 4 Hz) comes
  from a depolarising arousal current plus fluctuating background input,
  both scaled by the arousal level, and the slow GABA-B inhibition from
  the reticular nucleus is nearly shut off when awake.
- Phase 5 is still being tuned: the choice in the world check is at
  chance (as it should be before learning), and the learned-weight
  readout is what tells whether training worked.
- Long-range pathways are scaled down (0.2-0.7 of the per-synapse
  strength the ports were calibrated with) because real source
  populations fire 2-4x faster than the generated stand-in trains; the
  factors live in `connectome.py` and were set on the whole-brain runs.
- **Corpus callosum loop test is underpowered (open item for PLAN Step
  5).** Baseline 13 Nov 2026 (scale 1.0, `results/run_all_s1.txt`): L/R
  L2/3 peak cross-correlation 0.14 with the callosum vs 0.12 without
  (+0.02, needs +0.05) -> FAIL; 7 Nov: 0.15 vs 0.08 (+0.07) -> PASS. The
  statistic (max |cross-correlation| over 13 lags of a 2.5 s recording)
  has a chance level of about 0.08-0.12 for unrelated signals, so both
  the pass and the fail are within noise; the model was left alone. In
  Step 5, make the test powered, not looser: 3 seeds, a 10 s run, the
  mean cross-correlation within +-10 ms (not the max of absolute values);
  pass when "with" exceeds "without" by >= 3 standard errors and stays
  below 0.6. Also find out why the 100 ms envelope correlation without
  the callosum is 0.55 (7 Nov: 0.28): check whether the two sides share
  a stand-in input train or a start-up transient (measure from 1000 ms).
  15 Nov 2026 (after the sensory surround inhibition, L2/3 3.4 Hz): 0.08
  with vs 0.19 without -> FAIL. Still within the test's noise (chance
  level 0.08-0.12, and "without" has moved 0.08 -> 0.12 -> 0.19 between
  runs with no change to the callosum); recorded, not acted on. Whether
  the 3 Hz sensory L2/3 affects other areas is checked before PLAN Step
  4.2 (a 2 s full-brain run, every population against its range).

## Phase 5: learning a task the way the brain does

`world.py` is a two-alternative task: stimulus A or B lights up its own
patch of the sensory thalamus for 300 ms, a go cue then reaches the
striatum through the intralaminar thalamus, and the brain's response is
whichever half of motor cortex layer 5 rises more in the next 250 ms
(action 1 or 2). A correct response gives the dopamine cells a reward
current, a wrong one a dip, scaled by the reward prediction error
(outcome minus the value the brain has come to expect for that stimulus,
starting from zero: a naive brain expects nothing, so at first only
rewards teach). `plasticity.py` is the three-factor corticostriatal rule:
each cortex -> striatum synapse keeps an eligibility trace (1 s) of its
pre-post pairings above its own running average (a covariance rule, so
the background pairings every synapse gets carry no credit), and phasic
dopamine, read against the tonic level, turns eligibility into weight
change (+ for D1, - for D2). `run_task.py` runs trials, learns, and
reports the choices, the dopamine level and the learned weights from the
A and B columns onto each action channel.

The circuit for it: topographic sensory map, cortical columns, closed
cortico-basal ganglia-thalamo-cortical loops per action channel, D1 -> D1
collateral inhibition between channels (the striatum picks one), lateral
inhibition between the two motor representations in motor cortex (the
cortex follows), and a thalamostriatal go cue.

Lessons from the first runs: (1) the dopamine cells went into
depolarisation block under a 0.4 nA reward current and, later, under
prefrontal drive, and the model cell had no way out of it; they now have
a slowly inactivating persistent Na current and an M-current, which is
how real dopamine neurons recover, and `run_task.py` checks they are
still pacing at the end. (2) The learning rule compared dopamine with a
fixed level, so a drift of the tonic level read as punishment on every
trial; it now reads the phasic signal against a 10 s running tonic level.
(3) Plain pre-post pairing gave every cortex -> striatum synapse the same
credit, because the striatal cells fire only at the go cue, when every
column and both channels are active; the covariance eligibility, sharper
sensory columns, a stronger stimulus and striatal winner-take-all are what
make the credit specific. (4) Reading the action as a rise above each
half's own baseline turned the slow swings of the whole motor area into
"no action"; the action is now the half that out-fires the other.
(5) In the full brain the striatal decision was weak (winner D1 10-18 Hz,
GPi barely dipping) because of a wiring artefact: the fast-spiking
interneurons belong to no channel, so a channel-selective pathway
("post=ch0") fell back to reaching *all* of them, and every one of the 8
cortex -> striatum pathways gave each FS cell its full fan-in: ~120
inputs at 2x weight instead of the 20 they were calibrated with (FS 138 Hz,
smothering the D1 cells). Ports can now declare a *shared* fan-in
(`Region.port(..., shared=True)`): the assembly splits the port's k between
the pathways that reach the same cells, so every striatal cell keeps its
calibrated cortical fan-in (30 per MSN, 20 per FS cell) in any build. With
the FS fix alone the go cue gives a clean winner (D1 54/0, GPi 4/85 Hz),
but the old cortex -> striatum scale (2.0, 45 inputs per action-channel
MSN) then runs the resting striatum at D1 7 / D2 14 Hz.

The open conflict (4-trial probes, so noisy). Per-MSN cortical drive in
"units" = inputs x scale:

| setting | units per MSN (full brain) | rest D1/D2 Hz | decision | motor-loops test |
|---|---|---|---|---|
| FS fix, scale 2.0 (no MSN sharing) | 90 | 7.5 / 14 | 3 of 4 clean | PASS |
| FS fix, scale 0.4 (no MSN sharing) + go cue 0.006 | 18 | 3.7 / 1.0 | 3 clean + 1 partial, both actions | FAIL (L5 x1.198, needs 1.2) |
| shared, scale 0.6 + go cue 0.006 | 18 | 3.9 / 1.1 | 2 of 4 | FAIL (crossing: R granule not above L) |
| shared, scale 1.0 + go cue 0.006 (current) | 30 | 5.5 / 4.9 | weak (D1 <= 22 Hz, D2 11-15 in the window) | PASS |

The full brain decides best near 18 units; the motor-loops test passes
near 30, the drive it had at HEAD (15 inputs x 2.0 in a motor-only build).
FS cells are silent at rest under calibrated input (as in the loop test).
Also tried with scale 0.4: D1 -> D1 lateral inhibition x1.5 gives very
clean winners (37/1) but always the same channel (2 of 2 stimuli -> action
2, 4/4), which would stop the brain from ever trying action 1.
4-trial probes turned out to be too noisy to rank settings (the same
setting run at 6 and at 10 threads gave quite different trials). 12-trial
probes, go cue 0.006: scale 1.0 (current) -> rest D1/D2 5.6/6.1 Hz, a
clean striatal winner in 7/12 trials, 7/12 actions, channel 2 winning 6 of
7; scale 0.6 -> rest 4.0/1.2, 8/12 clean, 7/12 actions, channels 5:3
(before the fixes: 6/20 actions). The striatum is all-or-nothing: either a
strong winner (D1 ~40/2, GPi ~12/70) or neither channel responds (D1 1/1)
although the go cue arrives every time, which looks like the two channels
holding each other down; and about 1 in 4 wins does not reach motor cortex
when the whole motor area is busy (11-12 Hz). Learning should break the
tie (the rewarded channel's cortical weights give it the head start), so
the next test is the 60-trial run at scale 1.0.
(6) The 60-trial run at scale 1.0 (11 Nov 2026): behaviour FAIL, 16/60
correct, 5/30 in the second half, but the weight test PASSES by a wide
margin (channel 1 A-B +0.70, channel 2 B-A +0.29 w/w0, needed > 0.05):
the corticostriatal synapses learned the mapping and the choice ignores
it. Channel 2 wins most trials whatever the stimulus; by the end A ->
action 2 nearly every time, and as the value of A fell the prediction
error went to ~0 and learning on A stopped. The wiring into the two
channels is symmetric (synapse counts and weights within 1-3% at every
stage). Measuring weight x source rate into each channel: at rest every
excitatory input to D1 is balanced within 1%, yet channel 2's D1 cells
fire 5.4 Hz vs 3.4 Hz, and the rest follows from that (channel 2 inhibits
channel 1 18% harder, its relay half drives motor L5 27% more). The
go-cue (thalamostriatal) input dominates the resting D1 drive (~1870 vs
~250 from each cortical area) because the go-cue patch of the sensory
relay fires ~20 Hz between cues; so the D1 -> D1 competition runs all the
time, locks in whichever channel gets ahead, and the learned cortical
weights (a seventh of the drive) cannot overturn it.
(7) Phasic go cue (11 Nov 2026): the go-cue trains now have no background
between cues (`world.GO_BACKGROUND_HZ = 0`; stimulus trains keep 8 Hz).
The go-cue relay patch drops from ~20 to 2.4 Hz between cues, D1 to
2.1 Hz. 8-trial probes (`probe_decision.py`): naive weights, striatal
winner channel 1 / 2 / none = 1 / 5 / 2 (both channels can win, still a
channel-2 bias); with the weights of run (6) imposed (`--learned 1`) the
striatal winner matched the stimulus in only 4/8, so those weights were too
weak to steer the choice. The 60-trial run (`task_learn_delay0_phasic`):
behaviour still FAIL but much better: first half 43%, second half 57%
(17/30; run (6): 17%), last 15 trials 10/15; the striatal winner matched
the stimulus in 13 of the last 18 trials. Unlike run (6), channel 1 now
wins A trials (A -> action 1 in 8 of trials 43-58), because value on A did
not collapse before learning could act. Weight contrasts are larger
(channel 1 A-B +0.81, channel 2 B-A +0.56, D2 now also biased: A -> action
2 D2 1.29). Remaining errors: channel 1 now sometimes wins B trials (52,
59), and ~1 in 5 trials gives no action. The trend is still rising at
trial 60, so the next step is a longer run (120 trials) before changing
the model.
(8) The 120-trial run (`task_learn_delay0_phasic120`, same settings, seed 1,
so a different A/B order): behaviour FAIL, first half 40%, second half 37%
(22/60), no rising trend (20-trial blocks: 7, 7, 10, 4, 8, 10 correct).
The 57% of run (7) was luck of the trial order, not learning. Yet the
weights encode the mapping more strongly than in any run so far (D1 w/w0:
A -> action 1 1.37 vs action 2 0.59; B -> action 2 1.82 vs action 1 0.80;
contrasts +0.58 / +1.23). So learning works and the decision does not
use it: the striatal winner matched the stimulus in 51/120 trials, the
wrong channel won in 47 and neither won in 22; and 41/120 trials gave no
action. The sensory L5 input that carries the learned contrast is only one
of four cortical inputs to each MSN, and the go cue (thalamostriatal)
still dominates the drive in the response window, so a near-even D1 -> D1
race decides the winner. Next: make the learned input matter in the
decision (go-cue weight `--ts`, the share of sensory vs other cortical
input to the motor channels), tested with `probe_decision.py --learned`
before another long run.
(9) Go-cue probe (8 trials each, the weights of run (8) imposed with
`--learned 1`): go cue 0.006 -> striatal winner right / wrong / none =
2 / 3 / 3, behaviour 2 correct, 2 wrong, 4 no action; go cue 0.004 ->
4 / 4 / 0, behaviour 3 / 2 / 3. Both at chance: weakening the go cue
does not make the learned weights steer the choice (at 0.004 channel 2
still won 3 of 4 A trials). The learned contrast itself may be carrying
little signal into the striatum; next, measure how selective sensory L5
columns are during the stimulus and what share of each motor-channel
MSN's input comes from sensory L5.
(10) Drive readouts (`probe_decision.py`, 8 trials, weights of run (8),
go cue 0.006). Sensory L5 is selective: column A / B fire 8.9 / 5.1 Hz on
A trials and 5.6 / 10.3 on B trials. But the input to the D1 cells is
almost all go cue: in the first 50 ms after the cue the excitatory drive
(sum of w x presynaptic rate per cell) onto channel-1 / channel-2 D1 is
thalamostriatal 7.4-7.6, motor L5 0.30-0.34, prefrontal L5 0.22-0.24,
sensory L5 0.22-0.26 (uS*Hz). The go cue is ~90% of the excitatory drive,
the same for both channels, and sensory L5 ~3%; the learned weights move
the channel difference by ~0.01, ~0.1% of the drive. The total excitatory
difference between channels (~1%) had the wrong sign on both stimuli and
did not predict the winner: the D1 -> D1 race is decided by noise. So
the learned signal is real but far too small a share of the input. Next:
cortex (sensory L5 in particular) must carry a large share of the
striatal drive, with the go cue as a smaller, gating input.
(11) Rebalancing probes (8 trials each, go cue 0.0025, `--sens-scale` on
sensory L5 -> striatum). Striatal winner right / wrong / none, behaviour
correct / wrong / no action:
sensory x5 naive: 2 / 4 / 2, 2 / 1 / 5 (channel 1 and 2 each won 3: the
channel-2 bias is gone, but 2 clear striatal wins never reached motor
cortex); sensory x5 + weights of run (8): 4 / 2 / 2, **6 / 2 / 0** (every
trial acted; excitatory drive difference had the right sign on both
stimuli); sensory x8 + learned: 2 / 4 / 2, 1 / 3 / 4 (FS cells driven to
12-20 Hz suppress D1). At x5 sensory L5 is ~27% of the early D1 drive (go
cue ~62%), from ~3%. Promising but 8 trials cannot separate 6/8 from
chance (p ~0.15); next, confirm x5 / 0.0025 with 16-trial probes.
(12) 16-trial confirmation at sensory x5, go cue 0.0025. Learned weights
(run 8): striatal winner right / wrong / none 9 / 6 / 1, but A trials only
3/8 right and B 6/8: channel 2 won 11 of 15, so mostly a channel-2 bias,
not the stimulus; behaviour 4 correct / 4 wrong / 8 no action. Naive:
winner 5 / 9 / 2, channels balanced (channel 1 won 6, channel 2 won 8);
behaviour 3 / 7 / 6. Not confirmed: the 6/8 of item (11) was noise. Two
problems with this setting: (a) striatal winners are weaker (D1 ~20 Hz
instead of ~45, GPi down to ~30 instead of ~10), so half the trials give
no action; (b) the imposed weights barely change the early sensory drive
onto D1 (A trials 1.41 / 1.44 vs naive 1.36 / 1.39), so weights learned
under the old input balance are a weak test of the new one.
(13) How big a bias does the striatal race need? (12 Nov 2026, logs in
`results/probes/`.) Reduced build, 8 trials, same seed, extra go-cue
weight onto channel-1 D1 only (`probe_decision.py --bias`): channel 1
won 4/8 at +0%, 5/8 at +3%, 5/8 at +10%, 8/8 at +30%. The race follows
a channel advantage reliably only at ~20-30% of the D1 drive; below
~10% trial noise decides it. The learned weights gave ~0.1%.
Then the full brain with sensory L5 given 2/3 of each MSN's fixed
cortical fan-in (20 of 30 synapses, A and B columns only: new pathway
`share` in `connectome.py`, probe `--sens-share 4 --sens-cols`), go cue
0.006 or 0.003, naive vs the run-8 weights imposed. Correct / wrong /
no action: go 0.006 naive 1/3/4, learned 2/2/4; go 0.003 naive 1/0/7,
learned 3/2/3. Not a meaningful improvement. The drive readout says
why: even with twice the synapses, sensory L5 gives only 0.25-0.4
uS*Hz onto D1 against 3.7-7.6 from the go cue (cortical synapses: 0.003
uS at ~7 Hz; go cue: 0.006 x2 at ~70 Hz). The whole cortical input is
~10% of the drive, so no reallocation of it, and no learned weights on
it, can reach the ~25% the race needs. And weakening the go cue alone
(0.003) leaves most trials with no action. Conclusion: with purely
additive inputs the go cue either dominates or fails to trigger; the
model needs cortex and go cue to combine multiplicatively (the go cue
gates, cortex chooses).
(14) Striatal bench, PLAN Step 1 (13 Nov 2026). `brain/bench_striatum.py`
builds the basal ganglia region on its own, with its inputs wired from
`connectome.PATHWAYS` (same shared fan-in), so later connectome edits
reach it too. Cortex and the go-cue relay are generated Poisson trains
at the rates measured in the full brain
(`results/probes/probe_full_ts0.006_L0.txt`; go relay 2.6 Hz at rest,
67 Hz during the cue). Trial timing and the reward prediction error come
from `world.Task`, learning from the unchanged
`CorticostriatalLearning`. Reward sets the dopamine level directly:
+0.2 nA gives x1.75 and -0.25 nA gives a full pause, smoothed with a
500 ms tau. Readout: the channel whose GPi falls most from its pre-cue
rate wins if it drops below 0.6x that rate (`--gpi-frac`); otherwise no
action. Speed: 21.5 s per trial at 10 threads, nearly all of it NEURON
integration (the Python feed takes under 2 s per trial), against the
plan's under 10 s; parallel sessions (5 x 2 threads) give an effective
~10 s per trial. The same seed gives the same decisions at 2 and 10
threads. Commands:

    python brain/bench_striatum.py --psychometric      # c = 0, 0.1, 0.2, 0.4, 0.8, 40 trials each, no reward
    python brain/bench_striatum.py --learning          # seeds 1-3, 120 trials, learning on

Psychometric (`results/bench_psychometric.txt`; c scales the matched
sensory-column -> D1 weights by 1+c and the crossed ones by 1-c; seed 1;
Wilson 95%): P(right) 48% [33-63] at c=0, 50, 48, 60% [45-74] at c=0.4,
62% [47-76] at c=0.8; P(none) 0-8%. Every decision is clean (winner D1
43-53 Hz vs loser 0-2, winner GPi 1-7 Hz vs loser 73-86), and at c=0
there is no side bias (A: 10/10, B: 11/9). So the race always produces a
winner, but even a +/-80% contrast on the sensory synapses barely steers
it. That matches item 13: the sensory synapses are about a third of the
~10% of the drive that cortex supplies, a few percent in all, and the
race needs ~25%.
Learning (seeds 1-3, 120 trials, right/wrong/none per 20-trial block):
seed 1 9/11/0 11/8/1 8/10/2 12/8/0 9/11/0 12/8/0; seed 2 9/9/2 9/11/0
14/5/1 14/5/1 13/5/2 10/7/3; seed 3 13/7/0 8/11/1 8/12/0 10/9/1 9/11/0
9/10/1. Second half right: 55% [42-67], 62% [49-73], 47% [35-59];
pooled 98/180 = 54% [47-62]. Instead of the mapping, learning settles
into a fixed action: in the second half, seed 1 picks action 2 on 23/30
A trials and 26/30 B trials, seed 3 picks action 2 on 28/30 A and
26/30 B, and seed 2 leans to action 1 (A 24/31 right, B 13/29). The
bench reproduces the full-brain failure (flat, about chance) and
contains the cause: the decision ignores sensory input, so reward can
only reinforce whichever channel happens to win, which gives a side bias.
The first learning run crashed at the very end, in the weight readout
(wrong keys passed to `learner.mapping`); its trial logs are kept in
`results/bench/run1_crashed/`. The rerun with the fix reproduced every trial exactly. Learned D1
weights (w/w0, sensory column -> channel; `results/bench_learning.txt`):
seed 1 A->ch0 2.22, B->ch0 0.54, B->ch2 1.45, A->ch2 0.53; seed 2 1.71,
0.76, 2.07, 0.43; seed 3 2.17, 0.77, 0.85, 0.90. Seeds 1 and 2 encode the
mapping strongly (3-5x within-channel contrasts), seed 3 only for
channel 0. Yet seed 1 still chose action 2 on 23/30 A trials. The weights
are learned; the decision does not use them (as in item 8 for the full
brain, and as the flat psychometric curve predicts). Not yet checked:
whether the learned motor/prefrontal -> BG weights, which carry no
stimulus information, are what holds the side bias (answered in item 15).
(15) PLAN Step 2: make the decision follow cortex (13-14 Nov 2026, bench,
seed 1, 40 trials per point, Wilson 95% intervals; files
`results/bench_gatemap*.txt`, `results/bench_psychometric_2*.txt`).
Gate map (`bench_striatum.py --gate-map`): winner-channel D1 rate for the
go cue alone (cortex silent), cortex alone (stimulus-period rates, no
cue) and both, 3 x 400 ms each, on a grid of cortex -> MSN weight factor x
go-cue weight factor. Criteria: go alone < 2 Hz, cortex alone < 2, both
15-40, rest D1 and D2 < 2. At the old setting (x1, x1) the go cue alone
drove D1 to 43 Hz and was 91% of the D1 drive. AMPA only, no grid point
passed: the two inputs add, and cortex alone or resting D2 crosses 2 Hz
before cortex counts (cortex x2: rest D2 2.7 Hz). A finer grid found one
marginal point, cortex x1.7 / go x0.2 (0.9 / 1.5 / 15.4 Hz) = step 2a; its
curve: 55% [40-69] at c=0, 68% [52-80] at 0.4, 88% [74-95] at 0.8, resting
D2 2.06 Hz in the task. Step 2b, NMDA on cortex -> MSN (AmpaNmdaSTDP, STDP
off, Mg block): ratio 1 needs cortex cut to x0.35 (pass at go x0.2: 1.6 /
0.2 / 17.4 Hz) and gave 80% at c=0.8 with an action-2 lean; ratio 0.3,
cortex x0.75, go x0.2 passed (1.4 / 0.4 / 16.6 Hz, rest 0.17 / 0.07 Hz)
and gave 48% / 68% / 98% at c = 0 / 0.4 / 0.8 with c=0 balanced (23 vs 17).
With NMDA the inputs multiply: at cortex x0.35 / go x0.1 each alone gives
~0 Hz, both 6.5 Hz. Step 2c, D1 -> D1 lateral strength x0.5 / 1 / 1.5 / 2 /
3 at the 2b point: c=0.4 right 75 / 68 / 62 / 70 / 70%, c=0.8 100 / 98 / 88
/ 85 / 80%; weaker competition gives the steepest curve, ties (no action)
stay at 0-5%; x2 locked to action 2 at c=0 (35 of 40). Chosen: x0.5 (LAT_W
0.012 -> 0.006). Now in `regions/basal_ganglia.py`: CTX_MSN_SCALE 0.75
(in-brain wiring only; the region's own generated test input keeps its
calibration), TS_SCALE 0.2, NMDA_RATIO 0.3, LAT_W 0.006.
Final curve, ITI 600 (the task's), stimulus column 9 Hz: c = 0 / 0.1 / 0.2 /
0.4 / 0.8 right 35 / 48 / 62 / 78 [62-88] / 98 [87-100]%; at c=0 action 1
won 15, action 2 22, none 3 (each action 35-65%: met, just); no action
<= 12%. All targets met, the c=0.4 one with a wide interval.
Drive share: by weight x presynaptic rate the go cue is still 73% of the
D1 drive at the chosen point and the stimulus-specific part only 1.3% (c=0.4)
/ 2.4% (c=0.8) - yet the curve is steep. Weight x rate ignores NMDA: the
cortical drive now acts mostly through NMDA current, which flows only
while the go cue holds the cell depolarised, so this measure understates
cortex. It is reported as computed, not corrected.
Step 2d, stimulus column rate (other column 5.2 Hz), ITI 600: c=0.4 right
78% at 9 Hz, 92% [80-97] at 12, 100% at 16 and 20; c=0.2: 62 / 80 / 72 / 82%.
The full-brain sensory L5 delivers 9 vs 5.2 Hz (ratio 1.7,
`results/probes/probe_full_ts0.006_L0.txt`). The bench needs that ratio to
reach 75% at c=0.4 on its point estimate, and ~2.3 (12 Hz) for the whole
interval to clear 75%.
Regression after the change (`run_all.py --only msn basal_ganglia
basal_ganglia-thalamus`): 3/3 PASS (rest D1 / D2 0.00 Hz, GPi 58 Hz; direct
path GPi 58 -> 20 Hz; dopamine loss GPi 57 -> 83 Hz; loop relay x8.3).
Finding, ITI carry-over: at a 400 ms ITI the naive network leaned to
action 2 at c=0 (28 vs 10) and repeated the previous trial's action 62-66%
of the time; at 600 ms 44-49% and no lean. So a 400 ms gap carries the
last winner into the next race. What carries over is not yet measured; the
likely candidate is the winning channel's D1 cells still being
depolarised (rest D1 before the stimulus 0.71 Hz at 400 ms vs 0.56 at
600), which gives them a head start that lateral inhibition amplifies.
The step-2a/b/c curves were run at 400 ms (shorter runs, no reward); the
final curve and 2d at 600 ms.
Diagnostic (i), the lock-in: seed 1's learned weights (Step 1, saved with
`--save-weights`) imposed on the Step 1 model, psychometric protocol, ITI
400. c=0, action 1 / action 2 wins: naive 10 / 28, all learned weights
12 / 25, sensory weights only (motor, prefrontal, association reset to 1)
23 / 14. The non-stimulus weights carry an action-2 bias; the sensory
weights alone push both stimuli toward action 1 (A->ch0 grew more than
B->ch2), not the mapping. Neither steepens the curve (c=0.8: 72 / 72 / 70%).
Diagnostic (ii), task-feedback change: a wrong action used to give r = 0,
so once V(A) fell to ~0 for a stimulus the locked-in channel kept getting
wrong, those errors gave RPE ~0 and no dip (seed 1 second half: 11 of 23
wrong A trials at -0.00 nA; in all, 16 / 5 / 12 unpunished errors in seeds
1-3). Now `world.OUTCOME`: correct r = +1, wrong r = -0.5, no action r = 0,
RPE = r - V(stimulus), in world.py and so in the bench (`--wrong-r 0`
restores the old rule). It punishes errors while V adapts, but an animal
that always errs on A settles at V(A) = -0.5 and RPE ~0 again; and with V
negative a "no action" now earns a small burst.
Eligibility: the old rule (pairings above each synapse's own average)
credited inputs firing at a constant rate whenever their target fired
(toy check: a constant 10 Hz input got 84% of a stimulus input's credit),
which is how motor / prefrontal inputs learned a side bias. Now a true
covariance, (r_pre - <r_pre>) x (r_post - <r_post>), rates smoothed over
50 ms, means over 20 s (cumulative until the run is 20 s old, after a
start-up bias was found); A_COV set so a stimulus input learns as fast as
under the old rule; old rule kept as `rule="pairing"` (`--elig pairing`).
Toy check (`python brain/test_plasticity.py`): constant input +0.8 vs
stimulus +22.9 (3%) without bounds. The rule's per-trial noise is about
as large as a stimulus input's signal, so with the bounds [0.2, 3] a long
run still spreads zero-mean weights (toy: sd 0.94).
Also: AmpaNmdaSTDP now follows weight[0] when STDP is off (before, a
weight changed after the run started was ignored, which would have broken
dopamine scaling and learning on NMDA synapses).
(16) PLAN Step 3: learning in the bench at the Step 2 point (14 Nov 2026;
120 trials from naive weights, seeds 1-3, ITI 600, new outcome rule;
`results/bench_learning_3_*.txt`). Second half right, pooled over the
three seeds (per seed in brackets), and the last 40 trials:
- pairing eligibility, stimulus 9 Hz: 58% [51-65] (60 / 67 / 48), last 40
  58%; seed 3 locked onto action 2 (59 of 59 actions in the second half).
- covariance eligibility, 9 Hz: 69% [62-76] (72 / 68 / 68), last 40 69%;
  no lock-in (action-2 share 32/55, 19/54, 31/59).
- pairing, 12 Hz: 94% [90-97] (100 / 100 / 83), last 40 97%; seeds 1 and
  2 reach 20/20 per block from trial ~41.
- covariance, 12 Hz: 83% [77-88] (77 / 87 / 87), last 40 83%.
Learned D1 weights encode the mapping in every run except pairing / 9 Hz
seed 3 (A->ch0 1.26, B->ch2 0.97). The covariance rule stops the lock-in
at 9 Hz and lifts it by ~11 points, but at 12 Hz it learns less than the
pairing rule: its weight contrasts are smaller (A->ch0 D1 0.95-1.23 vs
1.79-1.86), so A_COV, matched to the pairing rule on the toy, is too
small in the network (or its per-trial noise costs more there). The
success criterion (second half >= 75% in each seed) is met by both rules
at 12 Hz and by neither at 9 Hz (the cortex's real contrast).
(17) Checkpoint 3b (14-15 Nov 2026).
A. Sensory contrast in the sensory cortex alone (`probe_sensory.py`: the
area as the brain builds it, relay patches generated at the measured
rates - stimulus patch 75 Hz, other 10, go patch 2.6 / 67 during the cue -
topographic wiring from connectome.py, task timing, 20 presentations;
`results/probe_sensory_*.txt`). Baseline (g_col 1.6): L5 stimulus / other
column 8.1 / 5.4 Hz (ratio 1.51; full brain 9.3 / 5.4), L2/3 rest 10 Hz,
decoding 100%. Surround inhibition ("add": L2/3 of one column -> baskets
of the other columns, each column's baskets -> its own L2/3 and L5, on top
of the area-wide inhibition), x0.5 / 1 / 2 / 4: L5 ratio 1.61 / 1.62 /
1.78 / 1.98, but every rate falls (L5 rest 5.7 -> 2.8, L2/3 rest 10 -> 3).
Surround from L5 as well (x2): worse (1.55). g_col alone (2.5 / 4 / 6)
scales all of L5 (ratio stays ~1.55). Surround x2 + g_col 4 / 6: 2.34 /
2.35. "own" mode (the existing basket output re-aimed at its own column,
plus the cross-column excitation): at most 2.46 (x6, g_col 6), with L5
rest up to 7.5 and baskets at 39 Hz at rest (the cross-column drive is
active at rest too). Surround x3 + g_col 6: 2.96 (10.5 / 3.5 Hz).
Chosen: surround x4 ("add") + g_col 8: L5 12.7 / 3.0 Hz (ratio 4.28;
response window 7.0 / 3.3, 2.08), L5 rest 5.4 Hz (unchanged), decoding
100%; but L2/3 rest 10 -> 3 Hz: the "resting rates unchanged" criterion is
not met for L2/3. Now `cortex.AREA_OPTS["sensory_cortex"]` (was g_col 1.6
in assembly.py only, so the region test had run at 1.0). Tests: sensory
cortex region PASS (rest L4 8.9, L2/3 3.3, L5 5.5, L6 6.7 Hz, baskets 27;
before 11.7 / 11.2 / 5.4 / 7.2, 14), cortex-thalamus loop PASS.
B. Covariance rule scaled up (A_COV 0.04 x2 = 0.08, x2.5 = 0.10), bench,
120 trials, seeds 1-3, ITI 600; second half right pooled (per seed):
9 Hz: x1 69% (72/68/68), x2 74% [68-80] (78/70/75), x2.5 68% (70/67/68);
12 Hz: x1 83%, x2 78% (72/83/78), x2.5 86% [80-90] (78/88/92);
16 Hz: x2 98% [95-99] (95/100/100), x2.5 87% (73/100/88).
Pairing rule at 12 Hz (Step 3): 94%. Scaling the covariance term gives no
consistent gain (non-monotonic in every column); the rule seems limited
by its per-trial noise, which scales with the term, not by its rate. No
run locked in (action-2 share 37-60% in every second half). 16 Hz (ratio
3.1) is learned to ~98% at x2.
C. Weights by channel (`weights_by_channel.py`; saved weight files now
carry each synapse's channel; Step 3 files reconstructed by rebuilding
the wiring per seed; `results/weights_by_channel_step3*.txt`). Pairing,
9 Hz, seed 3 (the lock-in): motor half 1 -> action-2 D1 1.11 vs half 0 ->
action-1 D1 0.80, a side bias in an input with no stimulus information.
Covariance (all 27 runs): the two motor halves and prefrontal -> channels
0 and 2 stay within ~0.15 of each other (no side bias); prefrontal ->
both action channels rises evenly (1.0-1.3), -> channel 1 stays 1.0;
motor -> D2 rises 1.1-1.6 under both rules (normalisation compensating
for the falling sensory D2 weights).
(18) Before Step 4 (15 Nov 2026).
1. Response-window contrast. The sensory L5 ratio fell from 4.3 (stimulus
period) to 2.1 (response window). Time course (100 ms bins,
`probe_sensory.py`, now printed): at go-cue onset the go column jumps to
15 Hz and the stimulus column collapses from 8.5 to 4.3 Hz (surround
inhibition from the go-driven third column). Without the t2 -> t2
thalamocortical input (`--no-go-patch`) the go column stays at ~4 Hz and
the response-window ratio is 9.5 / 3.9 = 2.43 (target >= 2.5: not met).
The rest of the gap is an onset transient: the stimulus column fires
16-18 Hz in the first 100 ms and settles to a 9-10 Hz plateau (ratio
~2.4), which is what the response window sees; the stimulus-period ratio
(3.6-4.3) is inflated by the transient. Not adopted in the model.
2. Bench with the probe's measured L5 rates per epoch (`--sens-from`;
covariance x2, 3 seeds x 120): second half right 68 / 70 / 72% (with the
t2 -> t2 input) and 63 / 67 / 73% (without). Not met (>= 75% in every
seed). Of the actions taken, 79-93% are correct; the misses are no-action
trials (8-17 per seed in the second half, rising over the run): both D1
channels weak (3-9 Hz), D2 up (D2 rate per 20-trial block 3.1 -> 5.5 Hz).
At the old 9 / 5.2 Hz input (Step 3b) D2 stays ~5 Hz and no-action 0-1 per
block. Likely cause: the measured input is weaker overall (other column
3 Hz, rest 5.2, go column 4-8 during the cue, against 5.2 / 6 / 9), so D1
sits closer to its threshold than at the gate point chosen with the old
input, and moderate D2 growth tips trials into no action.
3. Full regression (`run_all.py`, scale 1.0): 37/38 PASS, corpus callosum
FAIL as on 13 Nov (now 0.08 with vs 0.19 without; L2/3 3.4 Hz, was
11.3). Association cortex, cortex-hippocampus-cortex and cortex-thalamus
PASS, but the first two do not involve sensory L2/3 (identical to 13 Nov),
so the only test that sees the 3 Hz sensory L2/3 is the callosum test,
which is underpowered (Step 5); the L2/3 cause is not established.

(19) Gate re-pick with the measured sensory input (15 Nov 2026).
1. t2 -> t2 thalamocortical pathway removed from the connectome (accepted
response-window L5 ratio 2.43). Regression at scale 1.0: quick 31/31 PASS;
cortex-thalamus loop FAIL, explained by the removal: L4 corr with input
0.50 (> 0.5 needed; 0.62 before), per column t0 0.56, t1 0.48, t2 -0.08
(t2 now has no thalamic input), t0 + t1 0.57. Test-definition change
(approved in review, 15 Nov 2026): L4 is scored over the columns that
receive thalamic input (t0, t1, read from the connectome), since column
t2 has no relay input and its correlation measures nothing; threshold
(> 0.5) unchanged. Re-run: PASS, L4 (t0, t1) corr 0.57.
2. Gate map, scale 1.0, sensory L5 from the probe (`--sens-from`,
`bench_gatemap_meas.txt`), cortex -> MSN 0.5-1.0 x go cue 0.15-0.4, NMDA
0.3, criteria tightened to go alone < 2, cortex alone < 2, both 20-35,
rest < 2: **no point meets them**. Go alone < 2 holds only up to go 0.2
(1.0-1.7 Hz there), cortex alone < 2 only up to ctx 0.875 (1.1 Hz); in
that corner "both" is at most 14.6 Hz (0.875 / 0.2). At ctx 1.0 "both"
reaches 19-30 but cortex alone is 2.4-2.9 Hz. The old 2b point (0.75 /
0.2) now gives 1.4 / 0.3 / 10.6 (16.6 with the old 9 / 5.2 Hz input).
More cortex rows cannot help (cortex alone already over 2 at 1.0). The
earlier NMDA 1.0 maps (old input) reached the same "both" at go 0.2
(17.4 at ctx 0.35) as NMDA 0.3 at ctx 0.75: the ratio rescales cortical
drive rather than sharpening coincidence, so with these criteria the gate
lacks about 5 Hz of coincidence gain. Stopped for review (PLAN S-A). Review: the band was a margin target,
not a stage criterion; the gate is judged functionally instead
(psychometric at ITI 600: premature actions < 5%, c = 0 each channel
35-65% and no action < 15%, c = 0.4 right >= 75%, c = 0.8 right >= 90%,
rest < 2 Hz) at P1 = 0.875 / 0.2 and P2 = 1.0 / 0.25.
(A first run at scale 4.363 by mistake gave the same picture:
`bench_gatemap_meas_scale4.363.txt`.)
3. Gate acceptance by function (review 15 Nov; psychometric, ITI 600,
measured input, 40 trials per c; `bench_psychometric_P1.txt`, `_P2.txt`).
P1 = ctx 0.875 / go 0.2: PASS (premature 0% at every c; c = 0 action 1 / 2
35 / 52%, none 12%; c = 0.4 right 88%; c = 0.8 100%; rest D1 / D2 0.66 /
0.76 Hz). P2 = ctx 1.0 / go 0.25: FAIL (c = 0 none 25%, rest D2 2.65 Hz).
4. Learning at P1 (covariance x2, measured input, 3 seeds x 120, exact early
stop; `bench_learning_P1i.txt`, `_P1ii.txt`), second half right:
(i) outcome rule as before (r = 0 on no action, so a dip once V > 0):
87 (stopped at 107 when seed 3 failed) / 70 / 68% -> FAIL;
(ii) no feedback on a no-action trial: 87 / 79 / 96% (pass certain at
trials 112 / 117 / 107) -> PASS. D2 rate in the response window is higher
under (i) (5.2-8.7 Hz per block against 5.3-6.5), but the mean D2 weight
per channel stays at 0.97-1.15 w/w0 in both (per-cell normalisation), and
the no-action count does not climb steadily under (i): the spiral is seen
in the D2 rates, not as a runaway. Adopted: CTX_MSN_SCALE 0.875 (TS 0.2,
NMDA 0.3 as before), A_COV 0.08, world.NONE_FEEDBACK False.

(20) PLAN S-B, the reduced loop (brainstem, thalamus, basal ganglia, sensory
and motor cortex), 120 trials, scale 1.0, settings of item 19 (16 Nov 2026).
FAIL, stopped at trial 80 by the exact early-stop rule (fail certain: 4
correct of trials 61-80; first half 22/60 = 37%). Right / wrong / none at
trial 60: 22 / 16 / 22. Winner D1 8-11 Hz (bench at the same point: 14.6),
no-action trials throughout, B trials mostly taken as action 1. Weights:
channel 1 prefers A (A-B +0.79) but channel 2 does not prefer B (B-A
-0.66): the D1 weights from B fell on both channels. Dopamine alive.
(The review's time-crunch cut at trial 60 did not apply: A1-A2 was 0.13.)
Cause, from the probes run beside it: the striatal inputs in the brain
are synchronous volleys, the bench's are Poisson. Population Fano factor
of L5 at rest (5 ms bins): motor cortex alone 1.8; with the thalamus 9.1;
reduced loop 10.8; full brain 64.5 (prefrontal 15-18, association 10-13,
sensory 6-8 in every build). Sources so far: the motor relay -> motor
cortex scale 2.0 (1.0 gives 4.0 with the thalamus, 3.1 in the reduced
loop) and, in the full brain only, the cerebellar return to the motor
thalamus (without the cerebellum: 10.0; deep nuclei fire in volleys,
Fano 7). Bench replay mode added to test against the brain's real input.

(21) Learning-run length (owner's decision, 16 Nov 2026; PLAN). A learning
run (bench, S-B, S-D) now passes at trial 80 if trials 41-80 hold >= 30
correct and more than trials 1-40 (certain from trial 60 on); otherwise it
runs on to 120 under the original criterion (trials 61-120 >= 45 correct
and more than 1-60). Both windows use the exact early stop
(`world.Task.run_verdict`, used by run_task.py and bench_striatum.py), and
every result records which criterion it passed by. Two chances to pass
are slightly more lenient than the single 120-trial criterion; the 75%
bar is unchanged. (As before, a run that is perfect from trial 1 cannot
pass: "more than the first window" is part of both criteria.)

(22) Homeostatic scaling of the MSNs' cortical input (17 Nov 2026, review
00:55; `plasticity.HomeostaticScaling`). Each action-channel D1 and D2 cell
keeps a slow running average of its own whole-trial rate and scales all
its cortical synapses by one gain g, multiplicatively, toward a target
rate (D1 3.5, D2 3.0 Hz: the whole-trial means of the S-A bench run that
passed, P1 with rule (ii), 3 seeds; not tuned). g moves at most 3% per
trial (eta 0.05, running average over 20 trials), bounded [0.5, 3]; a
settling phase (go cue, no reward, no learning) uses faster rates and ends
when the gains are steady. The go-cue synapses are not scaled. With
learning, the learner's per-cell normalisation holds each cell's total at
(starting total x g), so learning redistributes within a cell and
homeostasis sets the total; learned w/w0 is read with g divided out.
Switching: off by default everywhere (region tests and their calibrated
input never use it); bench `--homeo on [--homeo-settle N] [--homeo-g0
gains.npz]`, run_task `--homeo on --homeo-g0 gains.npz` (settled gains
from the bench written in as starting values).
Failure mitigation (PLAN, 17 Nov): run_task saves a checkpoint after
every trial (`brain/results/ckpt/<name>.npz`; `--resume`), checks the
leading signs at trials 20 and 40 (two together stop the run), and with
the bench drivers prints a manifest and refuses to start on uncommitted
model changes (`runguard.py`, log in `results/manifests.log`);
`smoke_then_run.sh` runs any command with 2 trials first; `watch_run.sh`
kills a run whose log is quiet for 10 minutes and resumes it once.

(23) The full brain's third channel, and the S-D setting (17 Nov 2026,
review 18:20 RETHINK and after). The non-motor channel (channel 1:
prefrontal / association loop) fired 7-8 Hz in the response window and,
through D1 -> D1 inhibition, held both action channels down; it was never
printed. Every bench / replay sweep since 16 Nov measured this, not the
gate (they were open loop and judged against the wrong picture). Fix:
`basal_ganglia.PARALLEL_LOOPS` (the motor and non-motor loops as separate
circuits: D1 -> D1 inhibition only between the two action channels;
prefrontal L5 reaches channel 1 only). In-brain probes (full one-sided
brain, 16 trials, naive weights, motor thalamocortical scale 1.0, dt 0.05):
inhibition from the non-motor channel 0.000; between the action channels
0.075 per Hz (LAT_W 0.006). The channels still tied (loop gain ~0.6):
x3 / x4 (0.226 / 0.300 per Hz) separate them (16/1, 2/15 ...); go cue x0.3
lifts the winner to 18.5-19 Hz. Lateral x4, go x0.3: no action 3/16
(19%), premature 0, rest D1 / D2 1.80 / 1.89 Hz, winner D1 18.5 Hz, motor
follows 13/13, actions 7 / 6. Not a full pass of the gate (no action
< 15%); started S-D under the review's rule "15-25% no action with all else
in range: S-D anyway, judged on S-D". Written into the model:
PARALLEL_LOOPS on, LAT_W 0.024, TS_SCALE 0.3, motor relay -> motor cortex
1.0. dt 0.05 (BRAIN_DT) passed every cell, region and loop test that ran.

(24) PLAN S-D, first attempt (18 Nov 2026, setting of item 23, motor
thalamocortical scale 1.0, dt 0.05, 120 trials max). FAIL, stopped at trial
111 (fail certain): trials 41-80 27 correct (pass-at-80 needs 30), trials
61-111 35 of 51. The striatum learned the task: correct on 98% of acted
trials from trial 41 (50 of 51; trials 81-111 23 of 23), weights A1 1.34 /
A2 0.50 / B1 0.47 / B2 1.71, weight test PASS, dopamine alive (4.4 Hz).
The misses are no-action trials (20 of 71 after trial 40; 13 on B): on
each the striatum chose the right channel cleanly (D1 0/23, 18/0; GPi
68/24) and motor cortex did not carry it past the 1.15 read-out ratio
(motor halves ~4-6 Hz, nearly equal). Next (review 02:55): the motor
thalamocortical gain (lowered to 1.0 for synchrony) with the learned
weights loaded, tc 1.5 and 2.0; the lower passing one gets a fresh S-D.
Log and checkpoint kept as sd_full_tc1.

(25) Motor thalamocortical gain back to 2.0 (18 Nov 2026, review 02:55).
Probes with S-D attempt 1's learned weights loaded (full brain, 16 trials,
no learning, dt 0.05): tc 1.5 no action 3/16, premature 0, 13/13 acted
correct, L5 ratio 1.37; tc 2.0 no action 0/16, premature 0, 16/16 correct,
motor follows 16/16, L5 ratio 1.55. Rest D1 / D2 in the learned state 3.4-3.6
/ 4.8-5.2 Hz at both (the rest criterion belongs to the naive gate; watched
in S-D). The lower tc with no action < 15% and premature 0 is 2.0: written
in; the official S-D is a fresh naive run at this setting (sd_full_tc2),
after motor-loops, cortex-thalamus and the basal-ganglia tests.

(26) **PLAN S-D PASS: stage 5 at scale 1.0** (18 Nov 2026). Full one-sided
brain (5794 cells, 9 regions), learning from naive weights, dt 0.05, settings
of items 19, 23 and 25 (P1 cortex 0.875, no feedback on no-action trials,
covariance x2, parallel loops, LAT_W 0.024, go x0.3, motor thalamocortical
2.0). Passed at trial 77 by the 80-trial criterion (trials 41-77: 31 correct,
1 wrong, 5 no action; trials 1-40: 30 / 1 / 9). Weight test PASS (channel 1
A-B +1.14, channel 2 B-A +1.35; A -> action 1 D1 1.44 vs action 2 0.50; B ->
action 2 1.85 vs action 1 0.30). Dopamine cells 4.5 Hz at the end. Note:
passed under the two-window rule (item 21), slightly more lenient than the
single 120-trial criterion. Tag pass-SD-18nov. Log sd_full_tc2.log.

## The nine modules and what each test checks

| module | signature test |
|---|---|
| brainstem | modulator groups pace at 1-5 Hz; pontine cells relay motor-cortex input (corr > 0.8); prefrontal drive raises the dopamine level |
| cerebellum | Purkinje simple spikes 30-100 Hz with complex spikes and a pause; sparse granule layer; deep nuclei silenced by a Purkinje volley then rebound |
| thalamus | relay mode under awake drive (corr with input > 0.7, few bursts); 7-14 Hz spindle when drive is withdrawn |
| basal ganglia | GPi pacemaking; direct path drops GPi, indirect path raises it; dopamine loss raises GPi and weakens the direct-path pause |
| hippocampus | sparse dentate; theta with cholinergic drive (septal pacing); throughput dentate -> CA3 -> CA1 |
| sensory cortex | resting state in range and irregular; a thalamic volley spreads L4 -> L2/3 -> L5 |
| association | responds to either input, more to both |
| motor | layer 5 output follows the drive pattern |
| prefrontal | stable with slow (AMPA+NMDA) recurrence |

Physiology that had to be respected to get these to pass is recorded in
each module's docstring (for example GABA reversal at -80 mV where the
model cells sit at -73 mV, the arousal knob of the thalamus, the medial
septum for theta, inhibition-stabilised cortex).

## The seven loop tests

olive-cerebellum-deep nuclei and thalamus-reticular live inside their
modules (their region tests are reused); basal ganglia-thalamus (direct
path releases the motor thalamus, indirect holds it); cortex-thalamus
(relay mode with layer-6 feedback, L4 follows); the motor loops (a motor
command crosses via the pons to the opposite cerebellum and returns to
the motor thalamus; the basal-ganglia loop engages); cortex-hippocampus-
cortex (dentate stays sparse, CA1 returns to cortex); corpus callosum
(hemispheres correlate without locking).

## Compute

Per `simulate()` the model runs multithreaded (`threads` in
`config.json`). The whole brain is about 290,000 compartments; on a
10-core M-series Mac expect roughly 10-15 minutes per simulated second,
so the 10 s stability run is about 2 hours. Modules alone take seconds to
a few minutes per simulated second.
