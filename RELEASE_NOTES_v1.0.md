# brain-sim Version 1.0 (20 Nov 2026)

A whole-brain spiking model in NEURON 9 (Python): 22 multi-compartment cell types, nine region modules, the loops between
them and the whole brain (about 11,000 cells at scale 1.0), every level with PASS/FAIL tests against physiological ranges.
In stage 5 the one-sided brain (5794 cells) learns a two-choice task from reward through dopamine and a three-factor
corticostriatal rule. This release is final: the repository is frozen at v1.0, and Version 2 is developed in `brain-sim-v2`.

## Verdicts (scale 1.0)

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

## Learning runs (stage 5; full one-sided brain, naive weights, dt 0.05)

Pass rule: at trial 80 (trials 41-80 at least 30 correct and more than trials 1-40), else at 120 (trials 61-120 at least
45 correct and more than 61 trials earlier); plus the weight test and dopamine cells alive.

| seed | trials 1-40 (correct / wrong / none) | second window | weight test | verdict |
|---|---|---|---|---|
| 1 | 30 / 1 / 9 | 31 / 1 / 5 in 41-77 | PASS | PASS at trial 77 |
| 2 | 24 / 4 / 12 | 30 / 5 / 4 in 41-79 | PASS (ch1 A-B +1.54, ch2 B-A +1.64) | PASS at trial 79 |
| 3 | 28 / 7 / 5 | 29 / 3 / 8 in 41-80; 44 of 60 in 61-120 | PASS (ch1 A-B +2.18, ch2 B-A +1.91) | FAIL by one trial in each window |

Dopamine cells 4.5 Hz in every run. In seed 3 the striatum learned (98% of acted trials correct); about 15% of trials end
with no action, which keeps accuracy at 72-73%.

## Powered whole-brain tests

The single-seed acetylcholine and sleep tests could not tell a pass from a fail (the same commit passed and failed on
different seeds). They were re-powered over brain seeds (10 s runs, stimulus from 5 s, verdict from the mean over seeds,
thresholds unchanged): sleep PASS (x1.76 over 3 seeds, needs x1.5), acetylcholine FAIL (x1.20 over 5 seeds, needs x1.3).
The corpus-callosum test is powered the same way (3 seeds x 10 s, needs 3 standard errors).

## Known limitations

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

## Viewer

`python brain/live_view.py` serves a 3D page at http://127.0.0.1:8765 that draws the cells of whatever runs, as it runs,
inside an averaged human brain surface. Checked on this release with a region test and a 2-trial stage-5 run
(`brain/results/viewer_check_v1.txt`). A full recorded learned run is in `brain/results/replay/sd_learned/`.

## What Version 2 will change

- An asynchronous, low-rate cortex in every area, and an asynchronous cerebellar output (more Purkinje cells per deep cell).
- Motor layer 5 split into striatum-projecting cells and output cells driven mainly by the motor thalamus.
- Cells with measured passive properties (membrane time constants of 10-40 ms), scored against data.
- Every whole-brain test powered over seeds from the start.
- The one-sided brain built without the same-side callosal loop (branch `fix-onesided`).
