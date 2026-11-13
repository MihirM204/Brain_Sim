# brain-sim: notes for Claude Code

A divide-and-conquer whole-brain model in NEURON 9 (Python). It follows the
design doc "brain-sim Whole-Brain Model: Design" (claude.ai artifact
VzEoQUpCHpWKHJLXy8DQZa; a PDF copy is in the claude.ai project "eBPU").
`brain/README.md` is the full description of the model, the tests and the
results so far; read it first.

## Working here

- Repo root: `~/Documents/GitHub/brain-sim`. Code lives in `brain/`.
- Always activate the venv first: `source ~/neuro-env/bin/activate`.
- Run every script from the repo root as `python brain/<script>.py`; the
  scripts chdir into `brain/` because the compiled mechanisms
  (`brain/arm64/`) load from there. After adding or changing a `.mod` file
  in `brain/mod/`, recompile: `cd brain && nrnivmodl mod && cd ..`.
- Long runs: prefix with `caffeinate -i` so the Mac doesn't sleep.
- zsh: don't put `# comments` after commands you paste; it errors.
- The Mac has 10 cores; `config.json` sets 10 threads.
- Conventions the owner asked for: live progress bars on long runs
  (`progress.ProgressBar`, print through the runner's `say()` so lines
  appear above the bar), keep `brain/README.md` updated with results and
  lessons, give step-by-step commands when handing anything back.
- Everything is test-driven: each cell, region, loop and the whole brain
  has PASS/FAIL tests with the expected range printed. Don't tune a number
  without re-running the tests that cover it.

## Test ladder (all PASS as of 9 Nov 2026 unless noted)

    python brain/run_all.py --scale 1.0 [--quick]  # phases 1-3 in one table (13 Nov baseline 37/38, callosum FAIL)
    python brain/run_all.py --scale 1.0 --only msn basal_ganglia basal_ganglia-thalamus   # after each change in PLAN steps 1-3
    BRAIN_SCALE=1.0 python brain/<runner>.py ...   # any runner at scale 1.0 (config.json: 4.363 = 50k)
    python brain/run_cell.py <cell>              # phase 1: 22 cell types
    python brain/run_region.py <region>          # phase 2: 9 regions
    python brain/run_loop.py --test all          # phase 3: 7 loops
    python brain/run_brain.py --test all         # phase 4: whole brain + ACh, sleep, Parkinson
    python brain/run_task.py --trials 6 --no-learning   # phase 5: world check (PASS)
    python brain/run_task.py --trials 60                # phase 5: learning (FAIL, being worked on)

Phases 3-4 were verified before the phase-5 wiring changes (columns,
thalamus -> L5, thalamostriatal input, BG channel restructure, closed
loops, D1 -> D1 lateral inhibition, motor-cortex competition, new
dopamine cell channels). They need re-running once phase 5 settles.

## Phase 5: where things stand (10 Nov 2026)

Task (`brain/world.py`): stimulus A or B (300 ms, topographic patch of the
sensory thalamus) -> go cue via the intralaminar route to the striatum ->
the action is whichever half of motor cortex L5 out-fires the other by
1.15x in the 400 ms response window (action 1 or 2) -> reward or dip
current into the dopamine cells, scaled by the reward prediction error.
Learning (`brain/plasticity.py`): three-factor corticostriatal rule,
covariance eligibility (pairings above each synapse's running average,
1 s trace) x phasic dopamine read against a 10 s tonic level, +D1 / -D2,
with per-cell normalisation. `brain/run_task.py` runs it and prints one
line per trial: `D1 a/b  GPi c/d  relay e/f  motor g/h` per channel.

Solved along the way (details in the README):
- Dopamine cells latched in depolarisation block -> new `napi.mod`
  (slowly inactivating persistent Na) + M-current; reward capped at 0.2 nA.
- Learning read dopamine against a fixed 1.0 -> now against tonic level.
- Uniform credit -> covariance eligibility, sharper sensory columns
  (`g_col` 1.6), stimulus 80 Hz, striatal D1 -> D1 lateral inhibition.
- Baseline-relative action readout -> relative (half vs half).

**Update 11 Nov 2026:** go cue made phasic (no background between cues);
60-trial run: second half 57% (was 17%), weights encode the mapping,
120-trial run: 37% second half, no trend (60-trial gain was luck), but
weights encode the mapping strongly -> the decision ignores learned input;
next: make it count (README item 8).

**Open problem: the striatal decision is too weak in the full brain.**
In the reduced circuit (brainstem, thalamus, BG, motor cortex) the go cue
gives a clean winner: D1 35-44 / 1-3 Hz, GPi 5-15 / 60, relay 7 / 0.3.
In the full one-sided brain (last 20-trial run) the winner reaches only
10-18 Hz, GPi dips only to ~42, relay and motor halves end up nearly
tied -> 14/20 "no action". Also a consistent bias: on A trials channel 2's
D1 beats channel 1's. Likely causes to test, in order:
1. Extra cortical input in the full brain (prefrontal, association, both
   L5 -> all BG channels) drives the striatal FS interneurons, which
   inhibit the D1 cells. Probe `--fs-w 0.0004`.
2. Prefrontal L5 -> ch0 and ch2 (connectome.py lines ~70-71) may be
   uneven by chance of sampling; check per-channel input rates.
3. Then the go-cue weight (`--ts`) and striatal competition (`--lateral`).

Probe script for this: `python brain/probe_decision.py [--fs-w W]
[--lateral X] [--ts W] [--tc S] [--small] [--trials N]` prints the
stage-by-stage choice plus FS and D2 rates (~3 min per trial).

Once the full brain makes a clean decision in most trials: run
`--trials 60`; success = second half >= 75% correct and the weight test
"striatal weights encode the mapping" passing (channel 1 prefers A and
channel 2 prefers B by > 0.05 w/w0). If the contrasts are positive but
small, run more trials (90-120) before changing the model.

## After that (the plan)

1. Re-verify phases 1-4 with the phase-5 wiring.
2. Working memory: `--delay 1000`, prefrontal persistent activity holds
   the stimulus across the gap (settings from the earlier stage-5 work:
   nmda_ratio 2.0, E->E STDP with normalisation, ie_gain 3.0,
   map_sigma 0.3, bg_scale 0.55, bg_noise 0.35).
3. Optional: reversal learning (swap the mapping mid-run).
4. Update the README and the design doc with results and figures.

## Known simplifications (be honest about these in write-ups)

- The value estimate behind the prediction error is kept in Python, not
  computed by the network.
- Reward reaches the dopamine cells as an injected current.
- Only corticostriatal synapses learn.
