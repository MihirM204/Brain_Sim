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

---

# Operating rules from 15 Nov 2026 (these override the checkpoint-by-checkpoint rule above)

Decided with the owner: keep going through routine checkpoints, sequence the
Mac better, stop runs early when the answer is certain, and count the finish
line at scale 1.0.

## The finish line

**Stages 1-5 pass at scale 1.0 (about 11,000 cells), same code, one table.**
The 50,000-cell confirmation and re-verification are a follow-up; do not run
anything at scale 4.363 unless asked.

## Autonomy: when to continue and when to stop

Continue without waiting for a review when a step meets its pass criteria.
When a step fails, try its listed fallbacks in order, one change per
experiment. **Stop and wait for a review only when:**

- a step's fallbacks are used up, or two attempts at it have failed;
- the next move would change a pass criterion, the task (world.py rules,
  trial timing, the readout), or the expected range of a cell or region test;
- a test that passed now fails and the change just made does not explain it;
- something not listed here needs more than 8 hours of computing.

Never loosen a criterion to pass it. The method rules above still hold
(40 trials per bench point, 3 seeds per learning condition, ITI 600, one
change per experiment, bench before brain).

## The checkpoint log and the review file

- `CHECKPOINT.md` (repo root): append an entry at the top for every step
  finished, with the numbers. First line of the file is the state:
  `STATUS: CONTINUING <step>` or `STATUS: WAITING <one-line question>`.
  Keep entries short; the detail goes in the README as before.
- `REVIEW.md` (repo root): written by the strategy chat. When you stop
  (WAITING), wait for it: poll its modification time in a background
  command (sleep loop, up to 8 hours), then read it and carry on. The owner
  may also paste a review by hand; either counts.
- Commit after every step (CHECKPOINT.md included; REVIEW.md too).

## The road, with decision rules

**S-A. Bench with the real sensory input** (in progress): gate re-pick,
then learning with (i) the current outcome rule and (ii) no feedback on
no-action trials. Pass: every seed >= 75% in the second half.
Fallbacks: (1) a gate point with more margin (both inputs 30-40 Hz);
(2) halve the learning rate of the D2 synapses. Then stop.

**S-B. Reduced loop** (brainstem, thalamus, basal ganglia, sensory and motor
cortex), 120 trials, live feed on. Pass: the stage-5 criteria (second half
>= 75% and better than the first, weight test, dopamine alive).
If it fails, read the stage-by-stage chain and take the matching branch,
testing each fix with 16-trial probes (learned weights imposed) before
another long run:
- the striatal winner is right on >= 75% of acted trials but motor cortex
  disagrees or does not act: strengthen motor thalamus -> motor cortex
  (x1.5), then weaken the motor-cortex competition;
- the measured sensory L5 ratio in the response window is below 2.3: fix
  it in the sensory probe first;
- no action on more than 25% of trials with a weak striatal winner: more
  gate margin (as S-A fallback 1);
- anything else: stop.

**S-C. Sensory L2/3 check**: 2 s full brain, every population against its
range. Only if something leaves its range, restore L2/3 with excitatory
background and re-measure the L5 contrast (must stay >= 2.3 in the
response window).

**S-D. Full one-sided brain, 120 trials: the stage-5 pass.**
If it fails where the reduced loop passed: measure the striatal operating
point in the brain (drive readout, go alone / both) and bring the
cortex -> striatum scale back to the bench's point. One attempt, then stop.

**S-E. Stages 1-4 on the final code, scale 1.0**: `run_all.py` (all cells,
regions, loops), `run_brain.py --test all` (stability, signatures,
acetylcholine, sleep, Parkinson), and the powered corpus-callosum test
(3 seeds, 10 s, mean cross-correlation within +-10 ms, with > without by
>= 3 standard errors, < 0.6). A fix inside one module is allowed when that
module's own tests pass and a short stage-5 check still passes (bench
learning, 1 seed, plus a 16-trial brain probe). Stop if a fix would touch
the striatal settings chosen in Step 2 or the learning rule.

**Done**: one table, five stages PASS, committed; README and CLAUDE.md
updated.

## Stopping a run early (exact, no loss of information)

A learning run passes when trials 61-120 hold at least 45 correct. Check
after every trial from 61 on:
- 45 correct already reached in the second half: the pass is certain; stop
  the run and record "passed at trial N";
- correct so far in the second half + trials left < 45: the fail is
  certain; stop the run;
- a condition needs every seed to pass, so once one seed has certainly
  failed, stop that condition's other seeds too, unless their logs are
  needed for the diagnosis.
Run at least 80 trials before any stop, so the weight table is meaningful.

## Using the Mac

- Measure once which split is fastest for the same total work (for
  example 5 processes x 2 threads against 3 x 3 and 2 x 5) and use it;
  never let processes x threads exceed the 10 cores.
- Sweeps and probes by day; single runs longer than 3 hours start in the
  evening, alone, under `caffeinate -i`. Do not start a sweep beside a
  long run.
- Live feed on for long runs (the owner watches them), off for sweeps
  (`BRAIN_LIVE=0`).
