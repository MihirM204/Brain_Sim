**This repository is frozen at v1.0. Version 2 is developed in `brain-sim-v2`.**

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
- A single run longer than 3 hours starts as soon as the cores are free,
  alone, under `caffeinate -i` (do not hold it for the evening). Do not
  start a sweep beside a long run; order the day so the Mac is never idle.
- Live feed on for long runs (the owner watches them), off for sweeps
  (`BRAIN_LIVE=0`).

## Pace (16 Nov 2026): the owner is short of time

- **Never wait when the cores are free.** Start the next run the moment the previous one ends, day or night.
  No run is held for a clock time, and nothing waits for a review unless the stop conditions above apply.
- **Keep the Mac full.** When a long run does not use all 10 cores efficiently, or while one is being prepared,
  run the next independent job in the remaining cores (probes and diagnostics for a later step, S-E items that
  do not depend on stage 5). The only pairing to avoid is two jobs whose timing results are being compared.
- **Prepare ahead.** While a run computes, write the code, probes and README text for the step after it, so
  nothing but computing sits between two runs.
- **Read REVIEW.md whenever a run finishes and before starting a step**, not only when waiting; a newer entry
  there overrides the order of work.
- **If a wait is unavoidable** (stop conditions), say in CHECKPOINT.md what you are doing meanwhile; there is
  almost always an S-E item that can run.
- Quality rules do not change: the trial counts, seeds, ITI, one change per experiment, and no loosened criteria.

## Learning-run length (owner's decision, 16 Nov 2026)

To save time, a learning run (bench, S-B, S-D) can pass at trial 80:
- **Pass at 80**: trials 41-80 hold at least 30 correct (75%) and more than trials 1-40, the weight test passes,
  dopamine cells alive. Stop there. Exact early stop inside this window: pass is certain once 30 correct are
  reached in trials 41-t (not before trial 60, so the weight table means something).
- **Otherwise the run continues to 120** under the original criterion (trials 61-120 at least 45 correct and
  better than the first half), with its exact early-stop rule.
- Record which of the two a run passed by. This gives a run two chances to pass, which is slightly more lenient
  than the original single criterion; say so in the README and the final table. The 75% bar itself is unchanged.
- Bench learning checks: 3 seeds, same rule.

## Failure mitigation (owner's request, 17 Nov 2026): lose minutes, not hours

Every item answers a loss we have already had (wrong-scale sweep 4.3 h, NEURON deadlock 3.6 h, two results lost
at the save, a crash in the final readout after 85 min, a queue script that ran nothing, a run held for the
evening, a long run on a gate that could not pass).

Before a run
- **Smoke test first.** Any run longer than 20 minutes is preceded by the same command with 2 trials (or 2 grid
  points), run through to the end: final readout, every file saved, the summary line. Only then the real run.
- **Manifest and guard.** Every run prints and logs: commit, scale, seed, threads, every knob, the output paths
  (absolute). Drivers refuse to start if the tree has uncommitted changes to model files, if an output path is
  not writable, or if the scale differs from the one asked for.
- **Gate before length.** No run longer than 1 hour starts unless its short acceptance check has passed.
- **Fallback written down.** Before a long run starts, CHECKPOINT.md says what will be tried if it fails, and
  that code or probe is prepared while the run computes.
- Batch scripts are bash with `set -euo pipefail`, absolute paths, and are dry-run once (echo the commands).

During a run
- **Checkpoint every trial.** Long runs append each trial to the log and save their state (weights, value
  table, trial index, random state) after every trial; `--resume` continues from the last one. A crash or a
  kill costs one trial, never the run.
- **Watchdog on every long run**, not only bench batches: no new log line for 10 minutes -> kill, resume from
  the checkpoint, note it. Also check free disk space and that `caffeinate` is holding.
- **Early warning.** At trials 20 and 40 of a learning run, check the leading signs: no action > 40%, winner D1
  < 12 Hz, dopamine cells < 1.5 Hz, any population out of range, and by trial 40 no channel contrast in the
  weights (A1 - A2 and B2 - B1 both < 0.1). Two of these together -> stop, keep the log, diagnose. Do not wait
  for the exact fail rule when the cause is already visible.

After a failure
- **Time box.** Three experiments or four hours on one problem without a pass -> STATUS: WAITING with the table
  of what was tried. Do not keep sweeping.
- **Hedge.** While the main line is tested, the spare cores develop the next-best fix in the bench, so a failure
  finds its replacement already half tested.
- **Roll back fast.** Commit before every run; tag every passing state (`git tag pass-<step>-<date>`), so a
  broken change is undone by a checkout, not by memory.
- One worker session only; a second session must not start runs.

## Rethink (17 Nov 2026): what changed in the method

Asked by the owner after three days without a passing gate. Read with REVIEW.md, 17 Nov 18:20.

- **Judge only in the closed loop.** The stand-alone striatal bench and the replay bench are open loop and
  disagreed with the brain itself. They stay as unit tests of the learning rule. Decisions about the gate, the
  competition and the readout are made on 16-trial probes in the running brain (probe_decision) and on S-D.
- **Print the whole decision path.** Every channel (both action channels and the non-motor one) and every stage
  (striatum, GPi, thalamus, motor cortex) appears in every trial line. The cause found on 17 Nov, the non-motor
  striatal channel suppressing both action channels, was invisible for a week because it was never printed.
- **Follow the brain's wiring before adding mechanisms.** The motor and associative cortico-basal ganglia loops
  are parallel and do not compete (`parallel_loops`). No new mechanism is added unless a closed-loop probe
  shows a specific need for it.
- **The strategy chat reads the raw logs** (trial lines and drive tables) at every review, not only the
  checkpoint summaries.
- S-B (the reduced loop) is a diagnostic again, not a gate: after `parallel_loops` the full brain's action
  channels are wired like the reduced loop's.

# Realism programme (owner's goal, 18 Nov 2026)

Owner, 18 Nov: "My aim is to make a hyper-realistic model of the brain. Do whatever is necessary to achieve that goal."
Stages 1-5 at scale 1.0 (the finish line above) stay as milestone v1. This section is what comes after it. It starts
when S-E passes; until then S-E has priority over everything here.

## What the goal can mean (so that nobody is misled)

- No complete, validated simulation of a human brain exists. The largest biophysically detailed simulation published
  so far is a whole mouse cortex: about 10 million neurons and 26 billion synapses, on the Fugaku supercomputer (Allen
  Institute and partners, November 2025). A human brain has about 86 billion neurons. This model has 11,460 cells on
  a laptop and runs several hundred times slower than real time.
- So realism here is not a cell count. It is a measured property: every part of the model is constrained by, and
  scored against, published measurements, and the model is as realistic as its scorecard says and no more.
- Four axes: (1) the parts (cells, synapses); (2) the wiring (who connects to whom, how strongly, how fast);
  (3) dynamics and function (states, rhythms, learning, behaviour, lesions); (4) coverage and scale. On this Mac the
  gains are in 1 to 3. Axis 4 is reached by a hybrid (R7), not by adding cells.

## Rules of the programme

1. `main` always passes the ladder (run_all, run_brain --test all, S-D). Tag the S-E pass `v1-stages-1-5`. Every
   realism change is made on a branch and merged only after its gate.
2. Nothing counts as "more realistic" without a number: a change is justified by scorecard rows moving into range.
3. Sources: a target counts only if its source was opened and the number found there (paper with table or figure,
   or a database entry). No value from memory, by anyone, the strategy chat included. Rows without a checked source
   are listed as unverified and do not count in the score.
4. Never loosen a criterion. A target range is what the source reports. If the model cannot reach it, the row stays OUT
   and the README says so.
5. One change per experiment, cheapest level first (cell: seconds; region: minutes; loop; brain: hours). The full
   ladder is paid once per merged batch, not per change.
6. The README keeps two things current: the list of simplifications still in the model, and the scorecard percentages.

## R0. Freeze and measure (no model file changes)

- `brain/realism/targets.py`: one row per measurable quantity: id, level (cell / synapse / circuit / brain /
  behaviour), subject, quantity, unit, lo, hi, species, preparation (slice / anaesthetised / awake; temperature),
  source (authors, year, journal, DOI or PMID, where in the paper), verified (by whom, date), notes.
- `brain/realism/measure_cell.py`: the standard protocols on one cell, seconds each: resting potential; input
  resistance and membrane time constant (small hyperpolarising step); sag ratio; rheobase; f-I curve (slope, maximum
  sustained rate); adaptation index; spike half-width, amplitude and after-hyperpolarisation; spontaneous rate;
  rebound after a hyperpolarising step (spikes per burst, rate within the burst); latency to the first spike at rheobase.
- `python brain/realism/score.py [--level cell]` prints per row: model value, target range, IN or OUT, source; per
  level: "n of m verified targets in range"; and writes `brain/results/realism_scorecard.txt`.
- Circuit, brain and behaviour rows reuse what the tests already measure (rates, CV, synchrony, spindle power, theta,
  the learning curve) and add: the distribution of rates across cells, pairwise spike-count correlation, the ratio of
  excitation to inhibition per cell, the order of layer latencies after a thalamic volley.
- The first scorecard is the baseline. Its worst rows set the order inside R1 to R3.

Which features to score per cell type (the features are given here; every range comes from a checked source):

    l23_pyramidal, l6_pyramidal   regular spiking: rest, input resistance, time constant, rheobase, half-width, adaptation, f-I slope
    l5_pyramidal                  the same, plus sag (h-current), a doublet or burst at onset, lower input resistance than layer 2/3
    l4_stellate                   compact cell: high input resistance, regular spiking
    basket, striatal_fs           narrow spike, high maximum rate, no adaptation, fast time constant, steep f-I
    martinotti                    adapting, higher input resistance, rebound, sag
    relay                         two modes: tonic firing, and a rebound burst (spikes per burst, rate within it); sag
    reticular                     long rebound bursts; rhythmic bursting in the spindle band
    msn                           very negative rest, inward rectification, long ramp to the first spike, high rheobase
    pallidal (gpe, gpi), stn      autonomous firing rate, f-I; rebound burst (stn)
    dopamine, noradrenaline,      autonomous rate, spike width, sag, after-hyperpolarisation, response to steps
      serotonin, acetylcholine      (depolarisation block, pause after drive)
    purkinje                      autonomous simple spikes, maximum rate, complex spike (spikelets) and the pause after it
    granule                       very high input resistance, fast regular firing, no adaptation
    golgi                         pacemaking, sag, rebound
    deep_nuclear                  autonomous firing, rebound after inhibition
    olive                         subthreshold oscillation, low rate, coupling between cells
    dentate                       very negative rest, sparse firing
    ca3 / ca1                     intrinsic bursts (ca3); adaptation, sag, theta resonance (ca1)
    pontine                       regular relay firing

Where to take targets from (open and check each one): the Allen Cell Types Database (human and mouse cortical
cells), NeuroElectro (follow each value to the paper behind it), Hippocampome.org (hippocampal types), and the
original papers for the subcortical types. The strategy chat reviews the sources at each checkpoint.

## R1. Cells (cheap: seconds per test)

a. Four neuromodulator cell types (dopamine, noradrenaline, serotonin, acetylcholine) in place of one shared cell.
   First because the S-E failures of 18 Nov (acetylcholine, sleep) come from the shared cell having been changed for
   dopamine's sake. Each type gets its own channels and scorecard rows; brainstem region and the three whole-brain
   modulator tests re-run.
b. The cell types with the worst baseline scores.
c. Layer 5 in two types: intratelencephalic (to striatum and cortex) and pyramidal-tract (to thalamus and brainstem).
   In a real cortex the corticostriatal learning pathway and the motor output are different cells.
d. Interneurons that change function: the striatal cholinergic interneuron (its pause at reward cues gates
   corticostriatal plasticity) and the cortical VIP cell (disinhibition).
Gate: cell tests, cell scorecard, and every region that contains a changed cell.

## R2. Synapses

a. Short-term plasticity per pathway class (depressing or facilitating), from paired-recording data.
b. Receptor kinetics and NMDA:AMPA ratios per pathway class; slow GABA-B inhibition where it matters (thalamus, cortex).
c. One anatomical frame: every cell gets a position in the brain, in standard MNI space. Start from the viewer's
   atlas (brain/viewer/anatomy.js and the "anatomy" block of index.html: the fsaverage cortex with the model's four
   areas on its gyri, the cerebellum and brainstem surface, the deep nuclei at approximate places); conduction delays
   become path length / velocity by fibre class. The live feed then sends x, y, z, and the viewer shows the model's
   own coordinates (it already accepts `meta.z`).
Gate: synapse rows; loops re-run.

## R3. Wiring from data

Proportions of cell types per area; connection probabilities and in-degrees between layers from published tables;
long-range strengths in the rank order of tracer data. Gate: circuit rows.

## R4. Learning the way the brain does it (removes the three simplifications listed in CLAUDE.md)

a. The prediction error is computed by the circuit, not in Python. Reward arrives as an input that excites the
   dopamine cells; the striatum learns to inhibit them at the expected time of reward; an omitted reward gives a pause
   through an inhibitory relay. Test: the three classic signatures. Unexpected reward: burst. Predicted reward: the
   burst moves to the cue and the response to the reward shrinks. Omitted reward: a pause at the expected time.
b. More synapses learn. Cerebellum: parallel fibre to Purkinje depression driven by climbing fibres (test: a timed
   conditioned response). Hippocampus: one-shot association (test: recall from a partial cue). Cortex: STDP held stable
   by homeostasis and inhibitory plasticity (test: every population in range for 100 s while learning).
c. Tasks: delay (working memory), reversal, extinction.

## R5. States and rhythms against targets

Waking (asynchronous, irregular), NREM sleep (spindles, slow oscillation), hippocampal theta and sharp-wave ripples,
the beta rhythm of the basal ganglia without dopamine, gamma under drive.

## R6. Senses and a body

Real input (image patches through a retina and LGN stage) and a two-joint arm driven by motor cortex with feedback
through the cerebellum; the task becomes reaching to a target.

## R7. Coverage and scale

- Profile first (where the time goes). Measure CoreNEURON on the Mac's CPU. Its GPU mode needs the NVIDIA HPC SDK and
  NVIDIA hardware (NEURON documentation, "Getting CoreNEURON"), so it cannot use this Mac's GPU.
- 50k cells on the Mac (config scale 4.363) with the ladder.
- The whole brain by a hybrid: every region of a human connectome as a population model (weights and tract lengths
  from diffusion-MRI data), with this model's detailed circuits embedded in their places; checked against
  resting-state functional connectivity.
- More cells than that needs rented hardware: the owner's decision.

## Owner's decisions (asked 18 Nov; the default holds until answered)

Hardware: this Mac only. Species of the target data: human where data exist, otherwise rodent, stated in each row.
Deadline: none given.

## Expected pace

R0 about two days after S-E. R1 about a week. R2 and R3 about a week each. R4 about two weeks. R5 a week. R6 and R7
open. Each merged batch pays the full ladder (about 8 hours of computing), so batches are planned around nights.

## Pace: as quick as possible, on this Mac only (owner's answer, 18 Nov 2026, 12:53)

This replaces "Owner's decisions" and "Expected pace" above, and one earlier rule: "nothing in the model changes
before the tag" becomes "nothing changes on `main` before the tag".

1. **Two lanes, both always busy.**
   - Heavy lane (the cores): verification runs on `main`, whose working tree stays clean so the run guard never
     blocks it.
   - Development lane (one or two cores): the next batch, on branch `realism` in its own worktree
     (`../brain-sim-realism`). It starts now with R0 and R1; it does not wait for the tag. Cell protocols take
     seconds, so this lane never needs the heavy lane's cores.
2. **Working time step 0.05 ms for the whole ladder** during the programme (all cell, region and six loop tests pass
   at 0.05; every heavy run halves). 0.025 is kept for one confirmation run of each tag. Say which step a result
   was run at wherever it is reported.
3. **Three speed measurements**, each time-boxed, in the heavy lane's gaps. Adopt what gives at least 1.3x with
   the same test verdicts; otherwise write one line on why not and drop it.
   a. Threads (20 min). The Mac reports 10 cores and some are efficiency cores; NEURON's threads wait for the
      slowest at every step. Whole brain, 500 ms, alone on the machine, at 4 / 6 / 8 / 10 threads; then two jobs at
      once at 4 and at 5 threads each. Use the fastest layout for the big runs (the S-D seeds stay at 10 threads so
      that the three seeds are comparable).
   b. Profile (30 min). One whole-brain 200 ms: the share of wall time outside NEURON's own integration (callbacks
      per chunk, recording, the feed). Above 15%: fix the largest item.
   c. CoreNEURON on the CPU (2 h at most, only if (b) shows more than 85% inside NEURON): one region. Every .mod
      file must build for it and the per-chunk Python callbacks must still work. Its GPU mode needs NVIDIA hardware,
      so it is not an option here.
4. **Batches by level, one full ladder per batch** (not per change):
   - Batch 1, cells: the cell scorecard (R0) and R1a-d. Gate, bottom-up: cell tests and scorecard -> the regions
     that contain a changed cell (re-tuned inside the region, by its own tests) -> loops -> whole brain -> S-D.
   - Batch 2, synapses, positions and delays, wiring: R2 and R3 together, same gate.
   - Batch 3, learning circuitry: R4. Then R5 to R7.
   Inside a batch every change is still made and tested alone at the cheap levels. Only the hours-long levels are batched.
5. **Targets fast and traceable** (first pass; replaces going paper by paper):
   - Cortical cell types: the Allen Cell Types Database through `allensdk`
     (`CellTypesCache.get_ephys_features()`: 2,333 cells, 413 of them human, 56 features per cell). Target range of
     a feature = 10th to 90th percentile of the matching class: human spiny cells by layer for the pyramidal and
     stellate types; the mouse Pvalb, Sst and Vip lines for basket, Martinotti and VIP cells. The script that
     downloads and computes the ranges is the source check (`brain/realism/build_targets_allen.py`; keep the
     download cache out of git).
   - Subcortical cell types: NeuroElectro, release 5.0, the curated table `article_ephys_metadata_curated.csv`
     (linked from neuroelectro.org/api/docs): mean +/- SD across articles where at least three articles report the
     value, marked "database-level". A row that decides a change to the model gets its papers opened first.
   - Hippocampal types: Hippocampome.org.
   - Compare like with like: record species, preparation and temperature in every row, and measure the model
     under the same protocol (step lengths, the temperature the kinetics assume).
6. **No waiting on the strategy chat.** The decision rules in REVIEW.md cover the expected cases. WAITING is for
   a contradiction, or for anything that would move a pass line.
7. **Scope discipline.** A target that cannot be reached within half a day of work at the cell level is recorded
   as OUT with the reason, and the work moves on. The scorecard reports it; nothing is hidden and nothing stalls.

Expected pace on these terms: version 1 tagged within a day (the reruns today, the two seeds and the 0.025
confirmations tonight); batch 1 ready for its ladder in two to three days; batches 2 and 3 about a week each.


# Version 2 (proposed 20 Nov 2026 by the strategy chat; NOT started: waits for the owner's yes)

Why: Version 1 closed on 18 Nov (tag `v1-18nov`) with stage 5 on 2 of 3 seeds. Two days of diagnosis (REVIEW.md, 18-20 Nov)
showed the remaining faults are not gains to tune but properties of the model's operating point. Version 2 rebuilds on
the same code and the same test ladder with five requirements. It is the realism programme's R1-R2 with a sharper order.

Requirements (each has a measurement that already exists):
1. **Asynchronous, low-rate cortex in every area.** Layer 2/3 at 1-6 Hz; pairwise 50 ms count correlation <= 0.10 in
   every cortical population, measured in the assembled brain at rest (n11_scale.py / N12's table), not only in the
   region test. Starting point: the surround setting sensory cortex has (N12 k1).
2. **A cerebellar output that is not synchronous.** Deep nuclei pairwise correlation <= 0.15 with the motor relay
   <= 0.15 (N13's table). Means: more Purkinje cells per deep cell and more of both; more independent mossy sources.
3. **Layer 5 split in motor cortex (then elsewhere): IT cells to the striatum, PT cells as the output.** PT cells
   driven mainly by motor thalamus, low resting rate. The task's action is read from PT cells. Target: read-out
   distance >= 2.2 SD (readout_dprime.py) with premature 0.
4. **Cells with measured passive properties** (R0 scorecard: input resistance and time constant inside the Allen
   ranges for each cortical type first), synaptic weights re-derived from a stated conductance budget per cell.
5. **Tests that can decide.** Every whole-brain and behavioural verdict from >= 3 seeds with the precision stated
   (as the powered tests of 19 Nov); stage 5 judged on three seeds from the start; the one-sided brain built
   without the same-side callosal loop (branch `fix-onesided`).

Order (one requirement at a time; after each, the ladder up to the level it touches):
- V2-0: branch `v2` from main + `fix-onesided`. Baseline tables: N12's (correlations), N13's, R0 scorecard, read-out.
- V2-1: requirement 4 for the four cortical excitatory types and two interneurons; cell tests; scorecard.
- V2-2: requirement 1; cortical region tests; cortex-thalamus, cortex-hippocampus loops; the rest-brain table.
- V2-3: requirement 2; cerebellum region tests (incl. the deep-nuclear rebound); olive-cerebellum loop; the table.
- V2-4: requirement 3; motor cortex region test; motor-loops; corticostriatal input re-set by measurement.
- V2-5: whole brain (stability, Parkinson, powered sleep and acetylcholine, corpus callosum); then stage 5, three seeds.
Rules as before: never loosen a criterion; one change per experiment; a failing result is written as failing.
Honest estimate on this Mac: V2-1 and V2-2 two to three days each; V2-3 and V2-4 one to two days each; V2-5 two days
if it passes first time. About two weeks, with a checkpoint (tables above) after every step.
