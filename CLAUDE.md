**This repository is frozen at v1.0. Version 2 is developed in `brain-sim-v2`.**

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

## Test ladder (current results: brain/README.md)

    python brain/run_all.py --scale 1.0 [--quick]  # phases 1-3 in one table (13 Nov baseline 37/38, callosum FAIL)
    python brain/run_all.py --scale 1.0 --only msn basal_ganglia basal_ganglia-thalamus   # after each change in PLAN steps 1-3
    BRAIN_SCALE=1.0 python brain/<runner>.py ...   # any runner at scale 1.0 (config.json: 4.363 = 50k)
    python brain/run_cell.py <cell>              # phase 1: 22 cell types
    python brain/run_region.py <region>          # phase 2: 9 regions
    python brain/run_loop.py --test all          # phase 3: 7 loops
    python brain/run_brain.py --test all         # phase 4: whole brain + ACh, sleep, Parkinson
    python brain/run_task.py --trials 6 --no-learning   # phase 5: world check (PASS)
    python brain/run_task.py --dt 0.05 --modules full --trials 120   # phase 5: learning (v1: PASS on 2 of 3 seeds)

Phases 1-4 were re-run on the final (v1) setting on 18 Nov 2026: results in
brain/README.md, section "Version 1".

## Where things stand

Current state: brain/README.md, sections "Version 1" and "After Version 1: what the diagnosis found";
CHECKPOINT.md (first line = current state); REVIEW.md (reviews, newest first); PLAN.md (operating rules).
- Learning runs: `python brain/run_task.py --dt 0.05 --modules full --trials 120 --seed N --name X`
  (pass at 80 or 120, checkpoint per trial, `--resume`, early warning); long runs through
  `brain/watch_run.sh`; `brain/batches/` holds the batch scripts.
- Judge decisions in the closed loop (probe_decision.py prints all three striatal channels); the bench
  (bench_striatum.py) is open loop and only for unit checks of the learning rule.

## Known simplifications (be honest about these in write-ups)

- The value estimate behind the prediction error is kept in Python, not
  computed by the network.
- Reward reaches the dopamine cells as an injected current.
- Only corticostriatal synapses learn.
