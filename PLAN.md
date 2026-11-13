# Plan to pass stages 1-5 (written 13 Nov 2026)

Roles: strategy and review happen in the claude.ai chat (Fable); Claude Code
on the Mac (Opus) carries the steps out. Work through the steps in order.
Stop at every **CHECKPOINT** and report the numbers asked for; do not start
the next step until the checkpoint is reviewed.

## Where we are

| stage | state |
|---|---|
| 1 cells | passed 7 Nov; dopamine cell changed since (napi + M current), not re-run on the Mac |
| 2 regions | 8 of 9 result files are from 6-7 Nov, before the phase-5 wiring and before scale 4.363; the stored brainstem file says FAIL |
| 3 loops | 5 of 7 result files are from 7 Nov; BG-thalamus and motor loops re-run 11 Nov, PASS |
| 4 whole brain | 10 s stability PASS at 50k (12 Nov); acetylcholine, sleep, Parkinson last run 7 Nov on the old wiring |
| 5 task | world works, dopamine healthy, corticostriatal weights learn the mapping (contrast +0.58 / +1.23), behaviour at chance (37-40%) |

## Diagnosis of stage 5

The synapses learn; the decision cannot read them. Three separate causes,
all measured in README items (8)-(13):

1. **The go cue is the driver, cortex a rounding error.** ~90% of the
   excitatory drive onto D1 cells in the response window is the go cue,
   identical for both channels; all of cortex is ~10%, the learned part
   ~0.1%. In the striatum it is the other way round: cortex drives, and
   other inputs set whether the cell is in a state to respond.
2. **The race is insensitive.** A channel needs a 20-30% advantage to win
   reliably. Fast AMPA input into a hard winner-take-all amplifies the
   first few milliseconds of noise. Sensitive decision circuits integrate
   slowly (NMDA) and compete softly.
3. **The debugging loop is too slow and too noisy.** Each full-brain trial
   costs 3+ minutes, so settings were ranked on 8 trials, where 6/8 and
   chance cannot be told apart. Several conclusions had to be withdrawn.

Cause 3 is the one to fix first, because it is why 1 and 2 took a week.

## Step 0: make iteration fast and safe (half a day)

- **Scale switch.** `config.json` scale is 4.363 (50k cells, 23 min per
  simulated second). Add an override (`BRAIN_SCALE` env var or `--scale`)
  and develop at scale 1.0. 50k is for final confirmation only.
- **One regression command.** `python brain/run_all.py [--quick]` runs
  cells, regions and loops, and prints one PASS/FAIL table with the date
  and scale. `--quick` = cells + regions (minutes). Run it after every
  model change from now on.
- Run it now at scale 1.0 to get an honest baseline of stages 1-3 on the
  current code.

**CHECKPOINT 0:** the PASS/FAIL table at scale 1.0.

## Step 1: a striatal decision bench (the key method)

Divide and conquer, as in phases 1-3: test the decision and the learning
in the basal ganglia **alone** before the brain is around it.

`brain/bench_striatum.py`: the BG region with generated inputs that mimic
what the brain delivers, at the measured rates:
- cortical columns A, B and "other" (L5-like trains: stimulus column
  ~9 Hz, others ~5 Hz during the stimulus; all ~5 Hz otherwise), plus
  motor and prefrontal background;
- go-cue trains (silent between cues, ~70 Hz for 400 ms);
- action = the channel whose GPi falls furthest (below a threshold),
  else "none"; reward into `plasticity.py` through a dopamine level
  computed from the prediction error (no dopamine cells needed here).
The same `CorticostriatalLearning` code must run in the bench.

Two measurements, both cheap (target: under 10 s wall time per trial):
- **Psychometric curve.** Impose a weight contrast c on the stimulus
  column (w/w0 = 1+c onto the right channel's D1, 1-c onto the wrong
  one) for c = 0, 0.1, 0.2, 0.4, 0.8; 40 trials each, fixed seeds.
  Report P(right), P(wrong), P(none) with binomial 95% intervals.
- **Learning curve.** 120 trials from naive weights, 3 seeds.

**CHECKPOINT 1:** the psychometric curve and learning curve of the
*current* model in the bench. It should reproduce the full-brain failure
(flat curve, ~chance). If it does not, the bench is missing something:
find what before going on.

## Step 2: redesign the gate in the bench

Change one thing at a time, re-measure the psychometric curve each time.
Order (stop as soon as the targets are met):

1. **Cortex drives, the go cue gates.** Raise the corticostriatal drive
   and lower the go cue until, per MSN: go cue alone < 1 Hz, cortex alone
   (stimulus rates) < 1 Hz, both together 15-40 Hz. The MSN's own Kir
   down state is the non-linearity that makes this possible; map D1 rate
   over (cortical weight, go weight) on a grid first and pick from the
   map, do not hand-tune.
2. **NMDA on the corticostriatal synapses** (`ampanmda.mod` is already
   in the model; real corticostriatal synapses have it). The voltage
   dependence makes cortical input count once the go cue has depolarised
   the dendrite (multiplicative), and the ~100 ms decay integrates the
   input, which averages the noise out.
3. **Soften the winner-take-all.** Sweep the D1 -> D1 strength
   (`LAT_W`); find where the curve is steepest without ties.
4. **Sharper input.** If still short: the stimulus column is only 1.7x
   the others (8.9 vs 5.1 Hz). Raise the contrast of what reaches the
   striatum (target >= 3:1) and re-measure.

Targets (40 trials per point):
- naive (c = 0): each channel wins 35-65%, no decision < 15%;
- c = 0.2: right channel >= 75%;  c = 0.4: >= 90%;
- resting D1 and D2 < 2 Hz, GPi 50-70 Hz, and the four basal-ganglia
  region tests still PASS.

**CHECKPOINT 2:** the final psychometric curve, the settings, and the
basal-ganglia region test output.

## Step 3: learning in the bench

120 trials, 3 seeds, from naive weights. Pass = second half >= 75%
correct in all 3 seeds. Things to check if it stalls:
- one channel always chosen early: the D2 (no-go) weights of the wrongly
  chosen channel must grow on dopamine dips until the other is tried;
- value collapse: when a stimulus is always answered wrong its value
  goes to 0 and the prediction error vanishes; learning must still be
  possible from the first rewarded trial;
- weights at W_MIN / W_MAX (0.2 / 3.0) or erased by normalisation.

**CHECKPOINT 3:** three learning curves (20-trial blocks) and the final
weight table.

## Step 4: back into the brain

1. Reduced loop (brainstem, thalamus, basal ganglia, sensory and motor
   cortex), scale 1.0, 120 trials. Here the real sensory L5 and the real
   motor readout replace the generated ones. Expect two gaps to close:
   the real stimulus contrast, and striatal wins that do not reach motor
   cortex (about 1 in 4 now).
2. Full one-sided brain, scale 1.0, 120 trials: **this is the stage-5
   pass** (second half >= 75% and better than the first, weight test OK,
   dopamine alive).
3. One confirmation at 50k (overnight, ~30 h for 120 trials on one
   side; run 60 if that is too long and say so in the README).

**CHECKPOINT 4:** each run's summary lines.

## Step 5: re-verify stages 1-4 on the final wiring

`run_all.py` (cells, regions, loops) at scale 1.0 and at 4.363, then
`run_brain.py --test all` (stability, signatures, acetylcholine, sleep,
Parkinson) at 4.363. Parkinson matters most: `set_dopamine` and the
striatal wiring both changed. Fix what breaks without undoing stage 5,
and re-run the stage-5 pass if a fix touches the basal ganglia, the
thalamus or the cortex -> striatum pathways.

Done = one table, all five stages PASS, same code, committed.

## Rules of the method

- No conclusion from fewer than 40 trials in the bench or 16 in the
  brain; give the binomial interval with every proportion.
- Compare settings on the same seeds.
- One change per experiment; write the result in the README, including
  the failures.
- Never loosen a pass criterion to pass it. If a criterion looks wrong,
  raise it at a checkpoint.
- Run `run_all.py --quick` after every model change; commit every
  working step.
- Long runs: `caffeinate -i`, progress bar, results in `brain/results/`.
