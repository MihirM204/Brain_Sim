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

## Where things stand: Version 1 (18 Nov 2026, tag v1-18nov)

The full table, what made stage 5 pass, the simplifications and the open items are in brain/README.md,
section "Version 1"; the day-by-day log is CHECKPOINT.md (first line = current state) and the reviews are
REVIEW.md; PLAN.md holds the operating rules (early stop, failure mitigation, pace).
- Stages 1-2 PASS; stage 3 6 of 7 (corpus callosum FAIL); stage 4 3 of 5 (acetylcholine, sleep FAIL);
  stage 5 (full one-sided brain learns the task from reward) PASS on seeds 1 and 2, seed 3 FAIL by one trial.
- Stage-5 setting: basal_ganglia.PARALLEL_LOOPS on, LAT_W 0.024, TS_SCALE 0.3, CTX_MSN_SCALE 0.875, motor
  relay -> motor cortex 2.0, world.NONE_FEEDBACK False, plasticity.A_COV 0.08; runs at dt 0.05
  (`--dt 0.05`; tests stay at config.json's 0.025).
- Learning runs: `python brain/run_task.py --dt 0.05 --modules full --trials 120 --seed N --name X`
  (pass at 80 or 120, checkpoint per trial, `--resume`, early warning); long runs through
  `brain/watch_run.sh`; `brain/batches/` holds the scripts used for S-D and the seeds.
- Judge decisions in the closed loop (probe_decision.py prints all three striatal channels); the bench
  (bench_striatum.py) is open loop and only for unit checks of the learning rule.
- Next (review 15:58): the one-sided build without the same-side callosal loop (fresh S-D), the
  acetylcholine theta loss, the sleep spindle ratio, the no-action rate at dt 0.025; then the realism
  programme (PLAN, last section).

## Known simplifications (be honest about these in write-ups)

- The value estimate behind the prediction error is kept in Python, not
  computed by the network.
- Reward reaches the dopamine cells as an injected current.
- Only corticostriatal synapses learn.
