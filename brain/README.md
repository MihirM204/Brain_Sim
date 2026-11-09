# brain/ — the whole-brain model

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

Measured on a 10-core M-series Mac: a module takes 1-3 min per simulated
second alone; the whole brain about 5-6 min per simulated second (10 s in
about an hour when the machine stays awake - use `caffeinate -i`).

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
