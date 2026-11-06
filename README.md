# brain-sim

A biophysically detailed cortical network, built up in stages on a laptop with
the [NEURON](https://nrn.readthedocs.io) simulator. Every neuron is a
multi-compartment model (soma, axon and dendrites, with Hodgkin–Huxley ion
channels), wired into a small patch of cortex that learns with spike-timing-
dependent plasticity.

The long-term question is how computation emerges from realistic neurons. Each
stage adds one ingredient and is checked against what real cortex does before
the next stage builds on it.

| Stage | What it adds | Status |
|---|---|---|
| 1 | A single multi-compartment neuron | Working |
| 2 | A stable network of excitatory and inhibitory cells | Working |
| 3 | Learning (STDP): the network learns one pattern | Working |
| 4 | Competition: different cells learn different patterns | Working |
| 5 | Working memory: holding a pattern after the input ends | **In progress** |

---

## Quick start (macOS)

One-time setup:

```bash
xcode-select --install                 # Apple's compiler, needed for the synapse models
python3 -m venv ~/neuro-env
source ~/neuro-env/bin/activate
pip install neuron matplotlib numpy
cd ~/brain-sim
nrnivmodl mod                          # compiles mod/*.mod into ./arm64
```

Every new Terminal window:

```bash
source ~/neuro-env/bin/activate
cd ~/brain-sim
```

Run a stage (use your number of cores for `--threads`; `sysctl -n hw.ncpu` shows it):

```bash
python stage2_network.py --threads 10
open stage2_network.png
```

For long runs, put `caffeinate -i` in front of the command so the Mac doesn't
sleep. Rerun `nrnivmodl mod` whenever a `.mod` file changes; delete the `arm64`
folder first if the build seems stale.

---

## Files

```
brain-sim/
├── cells.py               Neuron models (pyramidal + basket cell), shared by all stages
├── progress.py            Terminal progress bar and the --live window
├── stage1_neuron.py       Stage 1: one neuron
├── stage2_network.py      Stage 2: the column; its build() is reused by later stages
├── stage3_learning.py     Stage 3: input layer + STDP
├── stage4_competition.py  Stage 4: normalization + lateral inhibition, 3 patterns
├── stage5_memory.py       Stage 5: recurrent learning, NMDA, memory task
├── probe_memory.py        Stage 5 tuning tool: parallel parameter sweeps
├── benchmark.py           Measures speed and memory on this machine
└── mod/
    ├── stdpsyn.mod        Synapse with STDP (input synapses, stages 3-5)
    └── ampanmda.mod       AMPA + saturating NMDA synapse with STDP (stage 5)
```

Each stage imports the previous ones, so keep all files together. Every script
saves a figure (`stageN_*.png`) and prints its key numbers.

---

## The stages

### Stage 1: a single neuron
```bash
python stage1_neuron.py
```
One pyramidal-style cell, 64 compartments. Shows spikes back-propagating into
the dendrites, distal inputs attenuating on the way to the soma, and the
firing-rate-vs-current (f-I) curve. Also benchmarks how cost scales with cell count.

### Stage 2: a stable network
```bash
python stage2_network.py --cells 500 --tstop 1000 --threads 10
```
80% excitatory pyramidal cells, 20% fast-spiking inhibitory basket cells, in
a cylinder of cortex. Nearby cells connect more often, axonal delays grow with
distance, and Poisson background input stands in for the rest of the brain.
The column widens as you add cells, so each cell keeps the same number of
inputs at any size. Prints a health check against cortical recordings (firing
rates, spike-time irregularity, synchrony).

*Result (500 cells):* excitatory cells 3.7 Hz, inhibitory 15.6 Hz, low
synchrony; all four checks pass.

### Stage 3: learning one pattern
```bash
python stage3_learning.py --cells 2000 --threads 10
```
Adds 200 input fibres onto basal dendrites through STDP synapses. Protocol:
test, train on pattern A 30 times, test again.

*Result (2,000 cells):* response to A rose from 15.4 to 19.2 Hz, versus 16.1 Hz
for an untrained pattern. Pattern A's input weights rose about 46%; the others
barely moved.

### Stage 4: competition, three patterns
```bash
python stage4_competition.py --cells 2000 --threads 10 [--live]
```
Adds synaptic normalization (each cell has a fixed budget of input strength)
and stronger lateral inhibition. Trains on A, B and C interleaved; D is the
never-trained control. Options: `--inhibition X`, `--no-normalize`.

*Result (1,000 cells):* cells strongly selective for a trained pattern rose
from 46/39/52 to 114/73/89; selective cells for untrained D fell. Decoding the
shown pattern from 25 random cells improved from 59% to 79% (chance 25%).

### Stage 5: working memory (in progress)
```bash
python stage5_memory.py --cells 1200 --threads 10 [--live]
```
The goal: after a 100 ms cue, the matching cell assembly keeps itself firing
through a 1 s delay with no input, while the others stay quiet, until a reset
clears it.

What it adds:
- **Plastic recurrent synapses.** Excitatory-to-excitatory connections learn,
  so cells that fire together for a pattern wire into an assembly.
- **NMDA receptors** (`mod/ampanmda.mod`). Slow (~100 ms), voltage-dependent
  current that mainly boosts cells that are already active. It saturates per
  connection, which caps how hard an active assembly can drive itself.
- **Topographic input map.** Each pattern targets a patch of neighbouring
  cells, so an assembly's members share many local connections. Patches scale
  with the column, so larger networks give cleaner assemblies.
- **Local excitation, broad inhibition.** Neighbours support each other;
  distant groups suppress each other.
- **Reset signal.** A burst of inhibition onto excitatory cells, standing in
  for the brain's "clear working memory" signal.

*Status:* with hand-wired assemblies, the probe (below) has found settings
where the network starts quiet, a cue switches its assembly on, the assembly
holds itself at 30-50 Hz through the 1 s delay while the others stay silent,
and the reset clears it. Not yet solved:
1. While a memory is held, activity spreads to cells outside the assemblies (~8 Hz).
2. Cueing the untrained pattern D can switch on a neighbouring assembly.
3. The full learning run hasn't yet been tested at a setting that passes.

---

## Tuning stage 5 with the probe

The full stage 5 run includes slow learning, so tuning uses `probe_memory.py`
instead. It skips learning, wires assemblies A-C in directly (D is left as the
control), and runs a short test for each setting:

```
settle + reset  ->  cue A  ->  1 s delay  ->  reset  ->  cue D  ->  1 s delay  ->  reset
```

Each setting runs in its own process on one core, so a 10-core Mac tests 10 at once.

```bash
caffeinate -i python probe_memory.py                    # default grid (18 settings)
python probe_memory.py --grid nmda_ratio=2.0,2.4 share=0.7,0.8 --set ie_gain=2.5
python probe_memory.py --one nmda_ratio=2.4 share=0.8   # inspect one setting in detail
python probe_memory.py --cells 2000 --jobs 8            # other sizes / core counts
```

A setting passes only if all of these hold:

| Check | Meaning |
|---|---|
| persists | A still fires late in the delay, clearly above other assemblies |
| quiet_start | No assembly is active before any cue |
| resets | The reset switches A off |
| control | Cueing untrained D leaves nothing behind |
| no_spread | Cells outside assemblies stay near baseline |

Results go to `probe_results.csv`. The best passing setting is saved to
`memory_params.json`, which `stage5_memory.py` loads automatically (or point
it elsewhere with `--params FILE`).

### Settings

These live in the `C5` dictionary at the top of `stage5_memory.py`; any of them
can be swept with `--grid` or fixed with `--set`.

| Name | Meaning | Current default |
|---|---|---|
| `nmda_ratio` | NMDA : AMPA strength on recurrent synapses | 2.0 |
| `nmda_sat` | Fraction of NMDA receptors one spike opens (0 = no saturation) | 0.3 |
| `share` (probe only) | Fraction of a cell's recurrent input from its own assembly | swept |
| `ie_gain` | Strength of inhibition onto excitatory cells | 2.5 |
| `ei_gain` | Strength of excitation onto inhibitory cells | 1.0 |
| `bg_scale` | Strength of background input to excitatory cells | 0.55 |
| `bg_noise` | Bumpiness of background at the same average (1 = stages 2-4, smaller = smoother) | 0.35 |
| `ee_sigma`, `ie_sigma` | Reach of excitatory / inhibitory connections (µm) | 100 / 250 |
| `map_sigma` | Size of each pattern's patch, as a fraction of column radius | 0.30 |
| `reset_w` | Strength of the reset signal | 0.1 |

Lessons from tuning so far:
- Assemblies scattered randomly through the column can't hold memories
  (members share too few connections); clustering fixed that.
- Without NMDA saturation, any setting strong enough to hold a memory ran away
  to ~40 Hz everywhere.
- Changing a connection's reach also changes how many connections each cell
  gets; the code rescales strengths so total input stays constant.
- Scaling assembly strength by a fixed multiplier favoured bigger assemblies;
  setting the share per cell equalizes them.
- Every simulation starts with a network-wide burst that can switch an
  assembly on; a reset during settling clears it.
- Smoother background (`bg_noise` 0.35) plus weaker background (`bg_scale`
  0.55) gave a quiet starting state in almost every setting.
- Before the network started quiet, strong inhibition (`ie_gain` 3.0)
  consistently prevented memory; it is being retested now that it does.

---

## Performance

`python benchmark.py` measures this machine at a few sizes and estimates run
time and memory for larger networks. Rough guide for an Apple Pro chip:

| Run | Approximate time |
|---|---|
| Stage 4, 2,000 cells | a few minutes |
| Stage 4, 10,000 cells | 30-60 min |
| Probe, 24 settings at 1,200 cells | about 70 min |
| Stage 5, 1,200 cells | 30-60 min |

Memory is rarely the limit: 10,000 cells use about 1-2 GB, 20,000 about 2.3 GB.
Cost grows a little faster than cell count, because synapses grow with it.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: nrnivmodl` or `No module named neuron` | Run `source ~/neuro-env/bin/activate` |
| `"mod" is not a folder` | You're not in the project folder: `cd ~/brain-sim` |
| `STDPSyn not found` / `AmpaNmdaSTDP not found` | Run `nrnivmodl mod` in `~/brain-sim` |
| `nrnivmodl` compiler errors | Run `xcode-select --install`, then retry |
| `zsh: killed` | Out of memory; use fewer `--cells` (or fewer `--jobs` for the probe) |
| Errors about `src_prob`, `sigma_path` or `ee_factory` | An old `stage2_network.py` or `stage3_learning.py` is still in the folder; replace it |
| Firing rates jump to 50+ Hz | The network has gone unstable (runaway excitation); weaken excitation or strengthen inhibition |

---

## Limitations

- **Scale.** A human brain has about 86 billion neurons; this runs thousands.
  The column is also about 20× less dense than real cortex.
- **Simplified cells.** Neurons have about 50 compartments and squid-axon
  (Hodgkin–Huxley) channels. Reconstructed cortical neurons have thousands of
  compartments and a dozen channel types.
- **Simplified learning.** Plain pair-based STDP plus explicit normalization;
  no neuromodulators, short-term plasticity or slow homeostasis.
- **Not a model of thinking.** These are building blocks (stable dynamics,
  learning, competition, memory) that are part of how cortex computes, not a
  replica of human cognition.

---

## Background reading

- Hodgkin & Huxley (1952). The original ion-channel model used in every cell here.
- Song, Miller & Abbott (2000), *Nature Neuroscience*. Competitive STDP, the learning rule in stages 3-5.
- Jahr & Stevens (1990), *Journal of Neuroscience*. The magnesium block of NMDA receptors.
- Wang (1999, 2001). NMDA saturation and persistent activity in working-memory networks.
- Brunel & Wang (2001), *Journal of Computational Neuroscience*. A spiking working-memory model with selective populations.
- Carnevale & Hines, *The NEURON Book*. The simulator.
