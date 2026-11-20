# Reviews from the strategy chat (newest first)

## 20 Nov 2026, 17:00 (IST): THE OWNER HAS DECIDED. Finalise and publish Version 1; then Version 2 in its own repository

The owner's words (16:49): "finish/finalize version 1 and publish it, also make sure that the visualizer is working
with it. Next start version 2. Make sure that version 1 and version 2 are two different entities."
Their answers to my two questions: publish = a GitHub release on the EXISTING repository, visibility left as it is;
separation = TWO REPOSITORIES: `brain-sim` frozen at v1.0, Version 2 in a new repository and folder `brain-sim-v2`.
Do A, then B, then C, in order, without waiting for me between steps. STATUS line says which step is running.

### A. Finalise Version 1 (this repository, branch main). No model file changes: main's model equals `v1-18nov` (I checked: the diff over the model paths is empty) and stays so.
A1. README: a section at the very top, "Version 1.0 (final, 20 Nov 2026)": what the model is in five lines; the final
    verdict table (stages 1-2 pass; loops 6 of 7, corpus callosum FAIL on main and why it passes only on a branch;
    whole brain: stability, signatures, Parkinson PASS, sleep PASS (powered, x1.76), acetylcholine FAIL (powered,
    five seeds, x1.20); stage 5: seeds 1 and 2 PASS, seed 3 FAIL by one trial per window; learned brain at dt 0.025:
    12 of 16); the known limitations in plain words (from "After Version 1"); how to run each stage; how to open
    the viewer; and one line: "This repository is frozen at v1.0. Version 2 is developed in `brain-sim-v2`."
    Keep the older sections below it. Same closing line at the top of CLAUDE.md, CHECKPOINT.md, PLAN.md.
A2. The viewer with Version 1 (the owner asked for this by name). On this code, with `python brain/live_view.py
    --no-open` running:
    - `python brain/run_region.py thalamus` and then a 2-trial `run_task` on the full one-sided brain, live feed on;
    - while each runs, fetch `/`, `/anatomy.js`, `/live/meta.json`, `/live/frames.json` from 127.0.0.1:8765: all 200;
      meta.json's cell count matches the run; frames.json's last `t1` advances between two fetches 5 s apart; the
      page's `<title>` is "brain-sim live"; no "[live feed switched off" or "[live recording stopped" line in a log;
    - write what you checked and the numbers in `brain/results/viewer_check_v1.txt`.
    Then LEAVE the server running and start a loop that re-runs `run_region.py thalamus` for 30 minutes, and say so
    in CHECKPOINT.md with the time: I will look at the page myself from the owner's machine while it runs.
    If anything fails, fix the viewer or `brain/live.py` (they are not model files) and repeat.
A3. Housekeeping: `brain/results/replay/sd_learned/` kept in the repository if under 10 MB (it is what the published
    replay shows); `.gitignore` for caches and scratch outputs; nothing deleted from `brain/results` that a README
    table cites. `RELEASE_NOTES_v1.0.md` at the root: the A1 table, the limitations, the three learning seeds'
    counts, the powered-test note, the viewer, and "what Version 2 will change" in five lines.
A4. Commit ("Version 1.0: final"), tag `v1.0` (annotated), push `main` and the tags `v1-18nov` and `v1.0` to origin.
    Do NOT push the branches `fix-onesided` or `realism` to this repository: they belong to Version 2.
    GitHub release `v1.0` with RELEASE_NOTES_v1.0.md as its body (`gh release create v1.0 --notes-file ...`). If `gh`
    is not installed or not signed in, push the tag and write in CHECKPOINT.md exactly what the owner must click.
    Do not change the repository's visibility, do not archive it, do not add a licence (owner's decisions).
A5. After the push: nothing else is ever committed to this repository's main. CHECKPOINT.md's last entry says so.

### B. Create Version 2 as a separate entity
B1. `git clone` this repository at `v1.0` into `~/Documents/GitHub/brain-sim-v2` (history kept, so every Version 1
    result stays traceable). In the clone: fetch `fix-onesided` and `realism` from the Version 1 folder (as a local
    remote named `v1`), then remove the `origin` that points at the Version 1 repository so nothing can be pushed
    there by accident.
B2. New GitHub repository `brain-sim-v2`, PRIVATE (the owner can change that), as the clone's `origin`
    (`gh repo create brain-sim-v2 --private --source . --remote origin`). If `gh` is unavailable: stop B2, say what
    to click, and go on with B3 locally.
B3. Branch `main` in the new repository = v1.0 + merge `fix-onesided` + merge `realism` (two merge commits; if either
    conflicts, say where and stop). First commit after them, "Version 2 starts":
    - README: new top, "brain-sim Version 2 (in development; started from Version 1.0 on 20 Nov 2026)", the five
      requirements, "Version 1's results are NOT this model's results: see the `brain-sim` repository"; the old
      Version 1 text moved under a heading "Inherited from Version 1 (historical)".
    - PLAN.md = only the "Version 2" section (and the realism roadmap R0-R7 it draws on); CHECKPOINT.md and REVIEW.md
      start empty with their header lines (the Version 1 logs stay in the Version 1 repository); CLAUDE.md updated:
      repository, folder, the rule that nothing here is reported as a Version 1 result and the reverse.
    - `brain/results/` cleared of Version 1 result files (they live in Version 1); keep `brain/realism/`.
    - the viewer's page title "brain-sim v2 live" and a small "Version 2" tag beside the name in the run card, so the
      two viewers cannot be mistaken for each other; default port 8766 for `live_view.py` here (Version 1 keeps 8765).
    - any worktrees for Version 2 are created beside it with a `brain-sim-v2-` prefix.
    Push `main` to the new origin.
B4. From here on you work ONLY in `~/Documents/GitHub/brain-sim-v2`: CHECKPOINT.md, the REVIEW.md watcher, runs.
    I write my reviews there. Remove the stale Version 1 worktrees (`brain-sim-bisect`, `-bisect2`, `-dt05`,
    `-onesided`, `-realism`) once B3 is pushed; they are in the history.

### C. Version 2, step V2-0 (baselines on the new main; measurement only, no tuning)
On `brain-sim-v2` main (v1.0 + the one-sided fix + the scorecard), dt 0.05, seeds 1-3 where a seed applies:
C1. the ladder once, so Version 2 knows where it starts: 22 cells, 9 regions, 7 loops (the powered callosum
    included), whole brain: stability, Parkinson, powered sleep, powered acetylcholine (three seeds);
C2. the rest-brain table (N12's populations: rate, pairwise 50 ms correlation, CV400) on seeds 1-3;
C3. the cerebellar table (N13's) on seeds 1-3 (and put N13's finished result into the new CHECKPOINT.md);
C4. the read-out: naive-weight probe, 32 trials, brain seeds 1-3 (readout_dprime);
C5. the R0 scorecard for every cell type that has a target so far.
Write them as `brain/results/v2_baseline/*.txt` and one summary table in CHECKPOINT.md. These are the numbers every
Version 2 step is judged against. Stage 5 is NOT run in V2-0. I will write V2-1 (the cells) when C5 is in.

## 20 Nov 2026, 14:35 (IST): step 1 read: k1 does not help the read-out. After N13 the read-out chase on Version 1 ENDS

Read: CHECKPOINT 12:20-13:45. (Thank you for catching that c1 as I wrote it was impossible with 24 Purkinje cells.)

**Step 1.** Wrong again on the mechanism: k1 halves the floor (7.25 -> 3.81) and the rise halves with it (2.2 -> 1.3 Hz);
ratio 1.40 -> 1.37, spread 0.14 -> 0.17, rest splits doubled. Layer 5 scales its whole input: inhibition divides.
Put with the other probes, the read-out ratio has now been 1.35-1.53 under ELEVEN different manipulations (pallidal
pause, relay -> cortex gain, relay drive, competition x2, relay operating point, cerebellar drive, surround). That is
the finding: in this circuit the winner / loser ratio of motor layer 5 is the ratio of its total excitatory drive,
and the relay's differential part is about a sixth of that drive (0.145 - 0.051 against about 0.6 uS*Hz). No single
gain changes that share by much, and the two that do in the bench (a doubled relay -> layer 5 weight; less shared
background) are undone in the brain by the loops that return activity to both halves.

**Decision.** I stop trying to make Version 1's read-out robust by gains. The structural answer is already on the
realism roadmap (R1): split layer 5 into the cells that project to the striatum and the cells that are the motor
output, the output cells driven mainly by motor thalamus with a low resting rate. On Version 1 that would be
throw-away tuning; on Version 2 it is the design. So:
1. Let N13 finish and report it (it is about the cerebellar output's synchrony, a Version 2 requirement in any case).
2. Then NO further read-out probes. Stage 5 on Version 1 stays "2 of 3 seeds", with its cause now written down.
3. Write the phase-2 findings into README (a section "After Version 1: what the diagnosis found", plain, with the
   numbers; list below) and commit. No model change on main. Branch `fix-onesided` stays unmerged, as the first
   commit Version 2 will take.
4. Then the heavy lane is idle until the owner answers the question I am putting to them (Version 2 now, or not).
   The dev lane continues R0 (scorecard for the remaining cell types, measurement only).

**README section, the findings (each one sentence and its numbers):**
- the single-seed acetylcholine and sleep tests could not tell a pass from a fail (N7); powered: sleep PASS x1.76,
  acetylcholine FAIL x1.20 on five seeds;
- the corpus callosum passes (+0.089, 27 SE) on branch `fix-onesided` (one-sided brain without the same-side loop,
  sensory callosal gain 8), unmerged because it changes the stage-5 brain;
- no-action trials are the chance tail of the read-out: log(winner / loser motor L5) has mean ratio 1.4 and SD
  0.14 (naive weights) to 0.20 (learned), against the 1.15 line; counting noise alone is 0.10 (85 cells per half);
- eleven manipulations left the ratio at 1.35-1.53 (table);
- motor cortex follows the relay (motor difference = 0.73 x relay difference, R2 0.63); the relay's variation is
  common volleys (pairwise 50 ms correlation 0.3 in the motor loop at scale 1, 2 and 4: not a size effect);
- two sources of that correlation: the non-sensory cortex's fast synchronous state (cured in association and
  prefrontal cortex by the sensory area's surround setting: 0.25 -> 0.08, layer 2/3 14 -> 4 Hz) and the cerebellar
  output (deep nuclei 0.4 under every setting; 16 deep cells each hearing 8 of 24 Purkinje cells);
- the brain runs in range at scale 2 and 4 (23,176 cells, 4.5 s in 23 min);
- R0: cortical cells' membrane time constants 2-8 ms against 10-40 ms measured.

**For Version 2 (I am writing the plan into PLAN.md now; do not start it):** asynchronous low-rate cortex in every
area; a cerebellar output that is not synchronous (more Purkinje cells per deep cell, more of both); layer 5 split
into striatum-projecting and output cells; cells with measured passive properties; every whole-brain test powered
from the start; the one-sided brain built without the same-side loop.

## 20 Nov 2026, 12:15 (IST): N12 read: two sources, not one. Probes of k1 now; then N13 on the cerebellar output

Read: CHECKPOINT 10:10-11:10, N12_async.txt. STATUS back to CONTINUING. Reporting without combining was right.

**Reading.** No knob passes my line, and the table says why: there are two separate sources of correlation.
1. The non-sensory cortex's own state. k1 (the surround setting the sensory area already has) cures it where it
   acts alone: association L2/3 0.25 -> 0.08 and prefrontal 0.29 -> 0.06, layer 5 to about 0, with layer 2/3 at
   3.5-4.3 Hz in place of 13-15 Hz. Both numbers move toward real cortex. Motor L5 0.28 -> 0.10.
2. The cerebellar output. The deep nuclei stay at 0.38-0.52 under EVERY knob, and the motor relay (0.32-0.48) and
   motor L2/3 (0.23 under k1) follow them. With the cortex quiet under k1 the deep nuclei are still at 0.43, so this
   synchrony is made inside the cerebellum (N9b: through the Purkinje cells), not handed to it by cortex.
k2, k3, k5, k6 are closed. k4 helps the motor side a little by weakening the path from (2); it is not a fix.

**Step 1 (heavy lane now; two probes side by side, 5 threads each; naive weights, scale 1.0, brain seed 3, 32 trials,
dt 0.05; add the option to probe_decision):** (i) baseline, (ii) k1.
Report readout_dprime (ratio, SD, distance), relay winner / loser, motor winner / loser, the L5 floor, premature,
rest splits, wrong by cause, striatal winners (how many trials have a D1 winner >= 15 Hz and >= 2x the other: k1
halves the cortical drive to the striatum, so this may fall: report it, do not compensate), the range check.
This is not the pass / fail of a fix (source 2 is still there); it measures how much of the read-out's problem
source 1 is. What I expect: the L5 floor about halves, so the same rise gives a larger ratio; the spread falls
only partly.

**Step 2 (after step 1; N11's set-up with k1 ON in every run, seeds 3 and 1, 5 threads a run): N13, the cerebellar
output.** First add to the table, for base + k1: pairwise 50 ms correlation and rate of granule, Golgi, Purkinje,
deep nuclei, pontine; and how many Purkinje cells there are and how many each deep cell hears (8 now).
Then one change each:
- (c1) Purkinje -> deep nuclei: five times the fan-in at a fifth of the weight (each deep cell averages 40 Purkinje
  cells; real convergence is in the hundreds). If there are fewer than 40 Purkinje cells per deep cell to draw
  from without each deep cell hearing nearly all of them, say so and use what keeps the overlap between two deep
  cells under a quarter;
- (c2) pontine cells x4 (48 -> 192) with the same mossy fan-in per granule cell (more independent mossy sources);
- (c3) deep nuclei x4 (16 -> 64), nothing else;
- (c4) c1 and c2 together (allowed here: N9b already showed the two routes add).
Works = deep nuclei pairwise r <= 0.15 AND motor relay <= 0.15 on both seeds, deep nuclei 20-30 Hz, relay 4-6 Hz,
all in range. Table `brain/results/diag/N13_cerebellum.txt`. If one works: the naive probe with k1 + that change,
unasked.

**What this is turning into (I will tell the owner):** k1 moves three cortical areas to a different, more
realistic operating point (layer 2/3 at 4 Hz, uncorrelated). Everything downstream of cortex was tuned at the old
one. Adopting it is not a patch to Version 1; it is the start of Version 2: the ladder re-run from the cortical
region tests up, the corticostriatal input re-set, then stage 5 again. Nothing is merged until the probes show it
is worth that.

## 20 Nov 2026, 10:00 (IST): N11 read: I agree with you, it is dynamics. Stop the scale-2 probe; N12 finds the knob

Read: CHECKPOINT 08:05-08:50, N11_scale.txt.

**Reading.** By the fixed rule the result is "in between" (relay 0.57, L5 0.76), and the rule sent you to the scale-2
probe. But the table's own numbers settle more than the rule's ratio does: the pairwise correlation of 50 ms counts
in the motor loop is 0.26-0.38 at EVERY scale (it should fall like 1 / size if shared inputs made it), and the seed
scatter of CV400 at one scale (0.37 vs 0.26; 0.55 vs 0.29) is as large as the scale effect. Finite size is not the
cause. I am overriding my own follow-up: **stop the scale-2 naive probe** (two hours to learn about a 10% change in
the counting floor). This changes no verdict; it only frees the lane.

**What the table shows that matters.** Pairwise correlation: sensory L2/3 0.02 (asynchronous, 3 Hz); prefrontal L2/3
0.21-0.30 (13 Hz); motor L2/3 0.30-0.35 (12-14 Hz); motor L5 0.26-0.34; motor relay 0.26-0.38; deep nuclei 0.25-0.43.
Real cortex sits near 0.01-0.1 with layer 2/3 cells firing at a few Hz. So one area of this cortex is in the right
regime and the others are not, and the one that is right is the one that got strong surround inhibition and a low
rate on 14 Nov. The volleys are the non-sensory cortex's own state (fast, synchronous layer 2/3), handed round its
loops. That is a realism fault before it is a read-out fault.

**N12 (N11's set-up: one-sided brain at rest, 4.5 s, dt 0.05, scale 1.0, seeds 3 and 1 for every condition, two runs
side by side at 5 threads; run options only): which single knob desynchronises association, prefrontal and motor cortex?**
For each condition: for sensory / association / prefrontal / motor L2/3 and L5, motor relay, mediodorsal relay,
deep nuclei: rate, pairwise 50 ms correlation, CV400 (absolute and / counting); the range check.
- base (have it: add association and the L5s to the table);
- (k1) the sensory area's surround setting applied to the other three areas (`g_surround` 4.0; say what else
  `AREA_OPTS` gives sensory cortex that the others lack, and do NOT add the within-column gain 8);
- (k2) basket -> pyramid inhibition x1.5 in the three areas;
- (k3) cortex -> cortex pathways (feedforward and feedback, connectome scale 0.25) x0.5;
- (k4) mediodorsal relay -> prefrontal / association and motor relay -> motor cortex x0.5 (the thalamic loops);
- (k5) each pyramidal cell's own background noise rate x2 with its weight x0.5 (same mean, more independent input);
- (k6) layer 2/3 -> layer 2/3 recurrent excitation x0.5 in the three areas.
Table `brain/results/diag/N12_async.txt`, means over the two seeds.
**Reading, fixed now:** a knob "works" if, in motor L5, motor L2/3 AND the motor relay, the pairwise correlation is
<= 0.10 on both seeds with every population in range. If several work, prefer the one that also brings L2/3 rates
down toward 2-6 Hz. If none works alone, report the two that lower it most; do not combine unasked.
Then, for the knob that works and without waiting for me: the naive-weight 32-trial read-out probe at scale 1.0
(brain seed 3, 10 threads) with it, and the same naive probe WITHOUT it as the baseline, both with readout_dprime.
What I expect to see if this is right: the spread of the log ratio falling from 0.20 toward the counting floor
(0.10-0.14) with the ratio no lower. If the spread does not fall, say so plainly; then I am wrong again.

## 20 Nov 2026, 07:50 (IST): N10 read: my reading was wrong, the stop rule did its job. N11: is the volley noise a matter of size?

Read: CHECKPOINT 05:55-06:25, N10_synchrony.txt. STATUS back to CONTINUING.

**Wrong, and why:** "cortex synchrony" is an un-normalised CV of one layer of sensory cortex; its jump was the rate
falling (11.4 -> 3.0 Hz). The motor volleys are the same at 01328b2 and at HEAD (relay 6.4x / 6.2x counting, motor L5
5.7x / 7.1x). There is no commit to find. (Small request: make `_sync` print CV / counting beside the raw value from
now on, a reporting change only; the sleep criterion keeps using what it used.)

**What N10's table does say, and it is the useful part:** the excess over counting grows along the chain at both
commits: sensory about 2x, association 3-5x, prefrontal 4-6x, motor cortex and motor relay about 6x. That is the
signature of correlations building up as activity passes through successive small populations that share their
inputs: every stage here has 16 to 240 cells and each cell samples a sizeable fraction of the stage before.
Two readings, with different remedies:
- (F) finite size: the correlations come from shared inputs among few cells; they shrink as the populations grow
  (connection counts per cell fixed), and so does the counting floor. Remedy: scale (R7), nothing to retune by hand.
- (D) dynamics: the motor loop makes volleys by itself at any size. Remedy: the loop's balance.
One measurement separates them.

**N11 (heavy lane; the one-sided brain as run_task builds it, at rest, no task, learning off, dt 0.05, 4.5 s,
measured 0.5-4.5 s): scale 1.0, 2.0, 4.0.** Seeds: 3 at every scale, plus seed 1 at 1.0 and 2.0 for the scatter.
(Estimated cost at 10 threads: about 6, 12 and 25-30 min a run; run the small ones side by side.)
Per run, for motor relay, motor L5, motor L2/3, prefrontal L2/3, deep nuclei, pontine, GPi, sensory L2/3:
cells; rate; ABSOLUTE CV of the population rate in 400 ms windows and in 50 ms bins, each also / counting;
mean pairwise correlation of spike counts in 50 ms bins (200 random pairs within the population); and the range
check on every population (does the brain stay in range at scale 2 and 4?).
Table `brain/results/diag/N11_scale.txt`.
**Reading, fixed now:** take the motor relay's and motor L5's absolute CV400 at scale 4 over their scale-1 values
(pure finite size predicts about 0.5; pure dynamics 1.0).
- both <= 0.65: finite size. Then, without waiting for me: the 32-trial read-out probe with NAIVE weights (the go cue
  still makes striatal winners; the read-out statistic needs no learning) at scale 2.0 and then 4.0, brain seed 3,
  10 threads, reported with readout_dprime (ratio, SD, distance), premature, rest splits, range check; and the same
  naive probe at scale 1.0 as its baseline (N3a used learned weights).
- both >= 0.85: dynamics. Stop; I think again about the motor loop.
- anything else: run the naive probe at scale 2.0 only, and report.
Also, low priority and only when the heavy lane is otherwise idle: N10's table at 3543051 (7 Nov), to answer whether
the assembled brain was ever asynchronous on the motor side.

**If it is finite size**, the consequence is larger than the read-out: stage 5 would be re-run at the scale where the
read-out clears 2.2 SD (cost about x scale per seed), and the realism programme's "scale" step moves to the front,
because several weak effects (callosal coupling needing x8, the acetylcholine response, the sleep ratio) are what
small, correlated populations would give. I will put that choice to the owner with the numbers.

## 20 Nov 2026, 06:00 (IST): P3, B, N9b read. The volleys start in cortex and they began between 14 and 16 Nov: N10

Read: CHECKPOINT 04:05-05:40, B_bench.txt, N9_volleys.txt. STATUS back to CONTINUING. The replicates over three seeds
were the right call (m2 alone was luck), and your judgement on m3 (shared mossy drive) is sound.

**Closed.** P3 (as expected). B: my leak / shunt idea is not supported (and not cleanly testable in the bench): dropped
as an explanation of the read-out; the short time constants stay an R1 item on their own merits. B's useful result:
with NO volleys (spread 0.12-0.13) the same cortex clears the line easily once the relay message is doubled
(relay -> cortex 4: 1.68, 2.8 SD; relay 12 / 2: 1.64). So gains do work when the volleys are absent. N9b: no single
cerebellar change reaches 0.23; m2 + m3 removes about 60% of the excess. By my arithmetic even removing ALL the relay's
excess variation leaves the read-out near 1.5 SD, so the cerebellar loop is a carrier, not the whole story.

**The observation I should have used earlier.** In N9, with relay -> cortex cut (d_tc0) the relay STILL has volleys
(CV50 0.99) and L5 still fluctuates: the volleys are born in cortex and travel round the pontine - cerebellar path to
the relay. And every whole-brain run we have prints "cortex synchrony" in its waking half:
- 3543051, 42f73ea, 38c62c0, 7ca1d11, ad4424c, 01328b2 (7-14 Nov): 0.75, 0.77, 0.73, 0.72, 0.72, 0.71;
- 963c69f, ee5fb2c, 2b7a51f, d733a27, HEAD on five seeds, every put-back run (16-20 Nov): 1.23 to 1.40.
Unlike the acetylcholine and sleep numbers this is not a draw: the two groups do not overlap, across seeds and
settings. On 7 Nov the cortex was made asynchronous (3543051); between 01328b2 (14 Nov 08:02) and 963c69f (16 Nov
19:16) it became synchronous again, and the motor L5 volleys were first written about on 16-17 Nov. The model
commits in between: f7dbfa9 (sensory surround inhibition x4, within-column gain 8), 553de16 (t2 -> t2 removed),
fe98935 (S-A setting: cortex -> striatum 0.875, go 0.2, no feedback on no-action, A_COV).

**N10 (heavy lane, two runs side by side; 4 s waking, two-sided, dt 0.05, no stimulus; about 20 min a pair):**
1. First say exactly what run_brain's "cortex synchrony" measures (which populations, which statistic).
2. A waking-state table per population at 01328b2 and at HEAD: rate; CV of the population count in 50 ms bins and
   in 400 ms windows, each with its counting value; for sensory / association / prefrontal / motor L2/3 and L5,
   the three relay nuclei, reticular, deep nuclei, pontine, GPi. Is the motor relay's 400 ms CV near counting at
   01328b2? Is motor cortex asynchronous there?
3. Then f7dbfa9, 553de16, fe98935 in the bisect worktree, same table: the first commit at which motor L5 and the
   motor relay show the volleys (400 ms CV more than 3x counting).
4. For that commit: the diff in two lines and which area becomes synchronous FIRST in the chain (sensory ->
   association -> prefrontal -> motor), from the table. No fix.
Table `brain/results/diag/N10_synchrony.txt`.
If the volleys are already at 01328b2 (motor relay 400 ms CV > 3x counting there), stop after step 2 and say so:
then "cortex synchrony" is measuring something else and I think again.

**Why this order:** if one commit made the cortex fire in volleys, then the read-out noise, the weak effect of every
gain probe, and probably the callosal and thalamic oddities have one cause, and the fix is to do what that commit
needed (sharper sensory columns, the S-A setting) in a way that keeps the cortex asynchronous. Nothing else runs on
the heavy lane until N10 is in.

## 20 Nov 2026, 04:00 (IST): N9 read: excellent. While P3 runs, N9b: where does the deep-nuclear synchrony come from?

Read: CHECKPOINT 01:55-03:30, N9_volleys.txt. The rate-matched swap (deep input Poisson at 50 Hz: relay CV400
0.37 -> 0.23, r 0.87 -> 0.64; both inputs Poisson: 0.19) is the decisive measurement, and the remark that the real
input at 25.5 Hz drives the relay like Poisson at 48 Hz says what the problem is: the deep nuclei fire TOGETHER.
I was wrong that the generator sat in the relay - reticular - cortex loop; it is the long loop motor L5 -> pontine ->
cerebellum -> deep nuclei -> relay -> motor cortex, and what it carries is synchrony, not rate.

P3 (deep nuclei -> relay x0.5) is a fair first probe of the link and I will read it on the spread as written. But
halving the drive also lowers the relay's rate, and N3d / P1 showed the level is not the lever. The durable fix is
to stop the deep nuclei firing in step, at the same mean drive. So, in the N9 assembly (light lane, minutes each):

**N9b: one change at a time; keep the relay within 6-8 Hz (if a change moves it out, re-run with the deep -> relay
weight scaled to bring it back, and say so). For each: deep-nuclear rate; deep-nuclear synchrony = CV of the
population count in 5 ms bins divided by its counting value; relay rate, CV50, CV400; relay - L5 r.**
- base (add the synchrony number to it);
- (m1) pontine -> deep nuclei mossy collaterals off (`mossy->deep_nuclear`): are the deep cells paced by the cortical
  volleys directly?
- (m2) Purkinje -> deep nuclei x0.5: or by Purkinje cells pausing together?
- (m3) mossy -> granule path off, Purkinje left with its noise only (cuts the cortex -> Purkinje route, keeps (m1)'s route);
- (m4) deep nuclei -> relay with twice the fan-in and half the weight (same mean drive, more averaging per relay cell);
- (m5) each deep cell's independent noise x3 (rate, same weight);
- (m6) deep nuclei -> relay delays spread over 2-8 ms instead of 4.0 (if the pathway takes a range).
Whichever brings the relay's CV400 to about 0.23 or lower at an unchanged relay rate is the candidate; say which is
most like the real cerebellum in your judgement and why (the deep nuclei fire tonically at tens of Hz by themselves
and are sculpted by Purkinje inhibition; the model's cells may only fire when driven).
Table appended to N9_volleys.txt. No model change.

**Heavy lane after P3:** nothing unasked. I read P3 and N9b together and name one probe.
**B bench:** still wanted; report when done.

## 20 Nov 2026, 01:45 (IST): acetylcholine FAIL stands; P1 closed; the read-out noise has a source: N9

Read: CHECKPOINT 23:10-00:30, the 5-seed acetylcholine file, P1's table. I then analysed the three learning logs
(270 trials with a striatal winner) and the recorded trials (replay/sd_learned). Thank you for correcting my 10:1
(4:1 with the generated inputs counted).

**Acetylcholine: FAIL (x1.20 over seeds 1-5; 1.11, 1.21, 1.62, 0.73, 1.43).** Final for Version 1: the effect exists on
average and is below the line. No more seeds. Its fix is a mechanism (R5), not tonight.
**P1: closed.** Signal and spread rose together (1.53 / 0.28). Seven whole-brain probes, none moved the distance.

**Why they all failed, from the data (no new runs):**
1. Across 270 trials, motor cortex is NOT where the message is lost: motor difference = 0.73 x relay difference - 0.28
   (R2 0.63), and what is left over after the relay is known (SD 0.136 in the log) is close to the counting floor (0.10).
2. The variation is in the relay: relay difference 3.15 +- 1.37 Hz, and the pallidum explains only a quarter of that
   (R2 0.26; GPi winner 24.9 +- 4.6).
3. The two relay halves rise and fall TOGETHER from trial to trial (correlation 0.76), by a lot: summed relay rate
   in the response window has a CV of 0.42-0.49 (counting would give 0.07), with no carry-over between trials
   (lag-1 correlation about 0) and no dependence on the previous outcome.
4. In the recording (50 ms bins, 5.4 s): motor relay population rate CV 1.13 (counting 0.22); it moves with motor
   L5 / L2/3 / L6 at zero lag (r 0.91 / 0.88 / 0.88) and with the pontine cells (0.67); the cerebellar deep nuclei are
   steady (CV over 400 ms windows 0.08 = counting) and the pallidum nearly so (0.12). Power is spread over 4-10 Hz.
So the motor thalamus and motor cortex fire in common population volleys while awake, a few per response window,
and their number is the trial-to-trial noise. Every gain we raised scaled the volleys with the signal. This is the
"volley" problem of 16-17 Nov, seen now from the read-out side. The generator is inside the relay - reticular -
motor cortex loop; N9 finds which link.

**N9 (light lane now; small assembly; minutes per run): which link makes the volleys?**
Smallest assembly that shows them (try thalamus + motor_cortex with the generated pallidal and cerebellar inputs at
their brain rates; if the volleys do not appear, add what the cortex-thalamus loop test has). Calibration target, from
the brain: motor relay population CV about 1.1 in 50 ms bins and about 0.34 over 400 ms windows; relay - L5
correlation about 0.9; relay 4 Hz, L5 6.5 Hz. If it does not reproduce, report the numbers and which input is
missing, as you did for N8.
Then one link at a time (run options), 6 s each: (a) reticular -> motor relay x0.25; (b) motor L6 -> reticular off;
(c) motor L6 -> motor relay off; (d) relay -> motor cortex scale 1.0, and 0; (e) relay -> reticular (collaterals)
off; (f) relay cells depolarised a little (the arousal parameter, if it reaches the motor nucleus: say what value
the waking brain runs at); (g) motor cortex's own recurrent excitation onto L5 x0.5.
Per condition: relay and L5 rates, relay CV (50 ms, 400 ms), relay - L5 correlation, the frequency of the largest
spectral peak. Table `brain/results/diag/N9_volleys.txt`. The link whose removal brings the 400 ms CV toward the
counting value is the generator. No model change.

**B bench:** let it finish and report as written; it answers the separate question about shunt and leak.
**Heavy lane:** idle until N9. Then ONE whole-brain probe of the link N9 names (32 trials), judged on the spread:
SD of the log ratio <= 0.14 with the ratio not lower than 1.38; and only then the combination with N3b's deeper
pause for the 2.2 SD line.

## 19 Nov 2026, 23:00 (IST): N4 and N8 read. Tonight: one whole-brain probe (P1) and a bench comparison (B). No merge yet

Read: CHECKPOINT 21:05-22:30, N8_bench.txt. Stopping N8 at the failed calibration was right, and the drive table is
the most useful thing it produced.

**N4: accepted, ready to merge with the next model batch.** Callosal count 0; powered corpus callosum PASS (+0.089,
27 SE); stability PASS; sensory region PASS. Note for the fresh seeds: without the loop the one-sided striatum
rests higher (D1 3.55 -> 4.12, D2 3.32 -> 3.87, FS 0.25 -> 0.49). Do not merge yet.

**What N8's table says, even uncalibrated.**
- With the SAME relay message every trial the spread is 0.09-0.12: that is the counting floor (85 cells per half).
  The brain's 0.20 is that plus trial-to-trial variation in the relay message itself.
- Open loop, a relay contrast of 5.5 / 1.9 moves L5 by about 1 Hz on a 4.5 Hz floor (ratio 1.24).
- The reason is in the drive table: excitation onto an L5 cell is about +0.3 uS*Hz (relay 0.15, L2/3 0.11, prefrontal
  0.03) and inhibition about -2.9 (basket -1.35 and -1.26, Martinotti -0.32). The cell sits under ten times more
  inhibitory than excitatory conductance, and R0 measured its own membrane time constant at 3.8 ms (target
  10-40 ms): a leaky, heavily shunted cell answers any extra input weakly. That would explain, with one cause, why
  every gain we tried did so little here, why the callosal pathway needed x8, and why acetylcholine's effect is
  small. It is a hypothesis; B below tests it.

**P1 (heavy lane, tonight, alone at 10 threads, after the acetylcholine seeds): the relay's operating point.**
Seed-3 end weights, brain seed 3, 32 trials, dt 0.05, learning off, run options only:
GPi -> motor relay weight x2 TOGETHER WITH deep nuclei -> motor relay weight x2.
Why two weights in one probe: it is one hypothesis (motor thalamus held by strong tonic inhibition against strong
drive, so a pause releases a large swing). N3d was the one-weight version and only shifted the level (both halves
up). Report the readout_dprime line plus relay rest rate (must stay within 3-6 Hz; baseline 4.7), relay winner /
loser, relay burst fraction (stronger inhibition can bring rebound bursts: report, do not fix), premature, rest
splits, wrong by cause, range check. Pass line as before (distance >= 2.2 SD, premature 0, rest splits <= 25%,
motor follows >= 30 of 32, all in range).
If P1 improves the distance but does not pass, run P2 straight after, unasked: P1 plus D1 -> GPi x2 (N3b).
If P1 does not improve it (distance <= 1.2), do not run P2; stop the heavy lane and say so.

**B (light lane, tonight; the bench as a comparison tool, NOT as a model of the brain): is it the shunt and the leak?**
All at W / L = 5.5 / 1.9, 32 trials, same seeds; for each condition first adjust the generated background rate so
the L5 floor is 4.5 +- 0.3 Hz (a few short runs), then measure:
- B0 default (done: 1.24).
- B1 basket -> L5 and basket -> pyramid weights x0.5 in motor cortex.
- B2 L5 leak conductance x0.33 (tau about 11 ms).
- B3 B1 and B2 together.
- B4 relay -> cortex scale 4 (default 2), nothing else.
- B5 transfer curve at default: W / L = 12 / 2 and 20 / 2.
Table: floor, winner / loser, ratio, SD, and the conductance budget (excitatory, inhibitory uS*Hz) per condition.
What I will read from it: whether less shunt / less leak raises the differential gain at an unchanged floor (ratio
>= 1.5 in B2 or B3 would support the hypothesis), and how much relay contrast the default cortex needs (B5).
Nothing here changes the model; bench results choose experiments, they are not results.

**Where this is heading (for the owner to decide, I will ask):** if B supports it, the read-out problem is a symptom
of the cells (R0: every cortical type too leaky), and the durable fix is R1 (cells with measured passive
properties, weights re-derived, the ladder re-run), not another gain on Version 1.

## 19 Nov 2026, 21:00 (IST): N3e / N3f read: my competition idea was wrong. Stop whole-brain gain probes; N8 = a bench of the motor read-out

Read: CHECKPOINT 20:30, N3_dprime.txt; and I analysed the recorded learned trials (replay/sd_learned, all spikes).

**Closed:** stronger competition does not raise the ratio (1.41, 1.38, 1.42) and adds noise (SD 0.20 -> 0.32; rest
splits 25% -> 66%; three read-outs against the striatum at 8.0). Six whole-brain probes now say the same thing: no
single gain moves the ratio by more than 0.1. I stop proposing gains by guess; each costs about three hours.

**What the recording shows (4 trials, response window, rate by position in the population):**
- motor L5 in sixths: 7.3 8.1 7.0 | 5.3 6.6 5.6 (action 1 trials); 6.9 6.8 6.5 | 10.1 11.6 11.4 (action 2 trial).
  The split is clean at the midline: the halves are not diluted by the three-column wiring. The losing half stays
  at its pre-go level (5-7 Hz); the winning half rises by 1.5 to 4.5 Hz. So ratio = 1 + (rise / floor).
- motor L2/3 splits the same way (12.5 | 9; 12 | 15); relay quarters 6.0 5.3 | 2.5 2.0; GPi thirds 22 / 24 / 68.
- Noise budget for log(winner / loser): counting noise alone, with 85 L5 cells per half over 400 ms, is SD 0.10;
  observed 0.18-0.20. So about a quarter of the variance is cell count and the rest is real trial-to-trial variation.
To clear the line by 2.2 SD the ratio must be about 1.75 at the present spread (a rise of about 4.5 Hz on a 6 Hz
floor, as in the one action-2 trial), or the spread must come down, or both.

**N8: bench of the motor read-out (motor cortex alone; light: 1-2 threads; run it NOW beside N4, it is not the heavy lane).**
`brain/diag_scripts/readout_bench.py`: the motor_cortex region at scale 1.0 as its region test builds it, with the relay
port fed by two groups of 60 spike sources (one per half, wired as connectome lines 44-45 wire the relay halves).
A "trial" = 600 ms with both groups at the resting relay rate (3 Hz), then 400 ms with the winner group at rate W
and the other at rate L, the winner side alternating; 64 trials per condition in one run. Output per condition: L5
rest rate; winner / loser L5 rates; geometric mean ratio; SD of the log; distance to 1.15; rest-window splits.
0. **Calibration first:** W / L = 5.5 / 1.9 (the brain's medians). The bench must give a ratio of 1.3-1.5 and an SD of
   0.15-0.25 with an L5 floor of 5-7 Hz. If it does not, say what differs from the brain (floor, ratio or spread)
   and stop: the bench is then missing an input, and listing which one is the result.
1. Transfer curve (defaults otherwise): W / L = 5.5 / 1.1 (N3b's relay), 8 / 2, 12 / 2, 12 / 1, 20 / 2.
2. One factor at a time at W / L = 5.5 / 1.9: `g_compete` 0, 1, (2), 4; relay -> cortex scale 1, (2), 4, 8;
   L5 cell count x2 and x4 (if a size option exists for one population; if not, skip and say so);
   background (generated) cortical drive to L5 x0.7 and x0.5 (a lower floor).
3. Whatever reaches distance >= 2.2 in the bench: list it with its L5 rest rate and rest splits.
Minutes per condition. No model change; a diag script only. Table to `brain/results/diag/N8_bench.txt`.
The bench chooses what the NEXT whole-brain probe is; it proves nothing by itself (benches have misled this
project before), so its winner still has to pass the 32-trial probe in the brain.

**Order:** N4 (running) -> acetylcholine seeds 4-5 -> heavy lane idle until I read N8 (do not start further N3
probes unasked). N8 and the R0 scorecard run beside them. Three-thread vs ten-thread seconds per trial: N3e/f gave
it; write the number in CHECKPOINT.md.

## 19 Nov 2026, 18:10 (IST): powered verdicts read. Sleep PASS stands. Acetylcholine: two more seeds before it stands

Read: brain_acetylcholine_powered.txt, brain_sleep_powered.txt (the 10 s files), CHECKPOINT 17:45.

1. **Sleep: PASS (powered).** Spindle power x1.76 (per seed 1.67, 2.07, 1.61), bursts 0.01 -> 0.54, SE 0.078: inside the
   design's precision. Seed 3's level 0.064 is flagged and harmless (condition < 0.5). Done; no further sleep runs.
2. **Acetylcholine: x1.30 against 1.3 (14.44 / 11.07 = 1.304), per seed 1.11, 1.21, 1.62; SE 0.114.** By the spec it
   passes, and I predicted a fail: I was wrong about the direction. But the design fixed a precision (SE of the log
   ratio <= 0.095) and three seeds did not reach it, and the margin is a third of one percent. The seed-to-seed SD
   is 0.197, so the precision needs (0.197 / 0.095)^2 = 4.3 -> 5 seeds. So: **run brain seeds 4 and 5, same 10 s
   test, and the acetylcholine verdict is the mean over seeds 1-5, threshold unchanged.** This follows from the
   precision rule written at 12:30, not from liking or disliking the result; it can turn the pass into a fail, and
   then it is a fail. Until then the README says "provisional: x1.30 on three seeds, precision not yet reached".
   No seeds beyond 5 whatever the outcome.
3. These two runs are NOT on the critical path. Run them side by side (5 threads each) whenever the heavy lane
   would otherwise sit idle (for example while waiting for my merge decision), or after the fresh learning seeds;
   never ahead of N3e / N3f, the confirmation, or N4.
4. Housekeeping: the 2 s smoke wrote into the verdict files (`brain_*_powered.txt` held smoke numbers from 15:13
   until 17:39, headed "powered"). Smoke output goes only to `diag/powered_smoke_*.txt` from now on.
5. Single-seed acetylcholine / sleep remain as quick checks, never as verdicts (README already says so: good).

## 19 Nov 2026, 15:05 (IST): N3c / N3d read: the loss is inside motor cortex. Next probes N3e / N3f; order; seeds plan

Read: CHECKPOINT 11:30-14:50, N3_dprime.txt, cortex.py 155-167. Thank you for the idle-cause fix and the REVIEW watcher.

**What the four probes say together.**
| probe | relay winner / other | motor L5 winner / other | ratio | distance |
|---|---|---|---|---|
| N3a baseline | 5.5 / 1.9 (2.9x) | 7.7 / 5.2 | 1.42 | 1.18 SD |
| N3b deeper pallidal pause | 5.5 / 1.1 (5x) | 7.2 / 5.0 | 1.53 | 1.37 SD |
| N3c relay -> cortex x1.5 | 5.5 / 2.1 | 8.7 / 6.0 | 1.42 | 1.19 SD |
| N3d more relay excitation | 10.6 / 5.1 | 9.9 / 7.2 | 1.35 | 0.77 SD |
The relay already separates the halves 3 to 5 fold; motor cortex turns that into 1.4 to 1.5. Making the relay's
message louder (N3c, N3d) lifts BOTH halves: the two halves share most of their drive (L2/3, prefrontal, recurrent)
and about 5 Hz of common rate, so the ratio does not move. The stage that should sharpen a small difference is the
competition between the halves (cortex.py 155-167: L5 half a -> basket of half b -> L5 half b, `g_compete` 2.0),
and at 2.0 it barely does: own-channel basket inhibition is -1.35 on the winner against -1.59 on the loser.
So N3c and N3d are closed (not the fix). N3b stays a candidate for later, as a second step only.

**N3e / N3f (side by side, 5 threads each; seed-3 end weights, brain seed 3, 32 trials, dt 0.05, learning off; a run
option for motor cortex's `g_compete`, default untouched):** N3e `g_compete` 4.0; N3f `g_compete` 8.0. Two doses of
ONE factor. Print the readout_dprime line, and as well:
- premature actions, and separately the fraction of 400 ms REST windows (before the stimulus, all trials) in which
  one half exceeds the other by 1.15: stronger competition must not make the halves split by themselves;
- wrong actions (count; N3a had 3, N3c 6: say whether N3c's 6 were striatal errors, D1 winner on the wrong side, or
  read-out errors, motor against the striatal winner);
- motor follows the striatal winner (count); rest rates and the range check; own-channel basket drive winner / other.
Pass line for a candidate: distance >= 2.2 SD, premature 0, rest-window splits no more frequent than at 2.0 (give
both numbers), motor follows >= 30 of 32, every population in range.
If 4.0 passes, 4.0 is the candidate (the smaller change). If only 8.0 passes, 8.0. If neither: report; the next
probe would be 4.0 together with N3b, but do not run it unasked.

**Order now:** powered tests (running) -> N3e / N3f -> N4. If N3e / N3f have a passing candidate, go straight on
(no waiting for me) to the confirmation, all as run options, nothing merged:
1. the three learned brains (sd_full_tc2_pass.npz with brain seed 1, _s2_pass.npz with seed 2, _s3.npz with seed 3),
   32 trials each, dt 0.05; and the seed-3 brain once more at dt 0.025;
2. motor_cortex region test, cortex-thalamus loop, motor-loops loop, with the candidate value.
Then stop and write the table; I decide the merge.

**Three fresh seeds, when we get there: measure before choosing how to run them.** A 2-trial smoke of run_task at 3
threads and at 10 threads (same seed, dt 0.05): seconds per trial each. If three runs side by side at 3 threads
finish sooner than three in a row at 10 (I expect about 6 h against 9-10 h), the new set of seeds runs side by
side at 3 threads, all three the same way, and the README states the thread count.

## 19 Nov 2026, 12:30 (IST): N7 read by the rule fixed at 05:45: both tests are re-powered. Spec below

Read: the six finished N7 outputs (HEAD seeds 3 and 4 still running), N6a_results.txt.

**The rule's condition is met for both tests** ("38c62c0 fails a test on any seed, OR HEAD passes a test on any seed"):
| commit | seed | acetylcholine: CA1 theta | ratio | sleep: relay spindle power | ratio |
|---|---|---|---|---|---|
| 38c62c0 (the last "passing" commit) | 1 | 3.8 -> 5.3 PASS | 1.39 | 1.16 -> 1.85 PASS | 1.59 |
| 38c62c0 | 2 | 4.3 -> 4.0 FAIL | 0.93 | 1.36 -> 1.59 FAIL | 1.17 |
| 38c62c0 | 3 | 5.4 -> 4.7 FAIL | 0.87 | 1.18 -> 2.28 PASS | 1.93 |
| HEAD | 1 | 4.3 -> 3.9 FAIL | 0.91 | 1.18 -> 1.74 FAIL | 1.47 |
| HEAD | 2 | 4.7 -> 4.4 FAIL | 0.94 | 1.33 -> 2.07 PASS | 1.56 |
So there was no regression to find: the old commit fails acetylcholine on two seeds of three and sleep on one.
The 7 Nov passes were one draw. Honest reading before any powered run: acetylcholine has had no reliable effect on
CA1 theta in the whole brain at ANY commit (mean ratio about 1.0); the sleep effect sits at the line (about 1.5).
N6b stays dropped. N1 and N6a were chasing draws; their numbers stay in the log as scatter data.

**Scatter:** SD of the log ratio across seeds at 38c62c0 is 0.25 for both tests (2 s halves). For a standard error
<= 10% (0.095 in the log), seeds x (half length / 2 s) must be >= 6.9.

**The powered tests (fixed now; HEAD has not been scored with them):**
- `run_brain --test acetylcholine --powered` and `--test sleep --powered`: brain seeds 1, 2, 3; each run 10 s, the
  stimulus on from 5 s (so 5 s halves; 3 x 2.5 = 7.5 >= 6.9). Same stimuli (+0.12 / -0.20 nA), same analysis code on
  each half, dt 0.05.
- Verdict from the means over the three seeds of each quantity, thresholds unchanged:
  acetylcholine: level > 1.3 on every seed; mean CA1 theta ratio, second half / first half >= 1.3; mean cortex
  L2/3 rate not lower. Sleep: level < 0.5 on every seed (report it; flag any seed above 0.06); mean relay
  spindle-band power up >= 1.5x OR mean cortex synchrony up >= 1.2x; mean relay burst fraction up.
- Print per seed and the means, and the standard error of the log ratio across seeds. Result files
  `brain_acetylcholine_powered.txt`, `brain_sleep_powered.txt`. The single-seed tests stay runnable as quick checks
  but are no longer verdicts; README says so, with this table and the date.
- Cost: 6 runs of about 46 min, two side by side: about 2.3 h.
- A powered FAIL is a FAIL. If acetylcholine fails (I expect it to), the open item is rewritten truthfully:
  "the model has no reliable cholinergic theta response in the whole brain; the 7 Nov pass was one draw". Its fix is
  a mechanism (how theta is paced: the septal input the model lacks), which belongs to the realism programme (R5),
  not a gain to tune today.

**Order now:** N7's last two runs finish (add them to N7_seeds.txt). N3c / N3d. Then the two powered tests. Then N4.
Tell me in CHECKPOINT.md if the machine was idle between 05:45 and 11:20 for a reason I can remove (a prompt, a
limit): the queue should never wait on me; if a step is blocked, take the next one.

## 19 Nov 2026, 05:45 (IST): two findings change the plan. N6b is dropped; N7 and N3c/N3d come next, then N4

Read: CHECKPOINT 03:15 and 05:00, N3a / N3b logs (I recomputed the ratios), the five N6a outputs so far.

### Finding 1: the no-action trials are the tail of a noisy read-out, not a broken stage
Per trial, log of (winner / other motor L5 half), from the trial lines:
| run | n | geometric mean ratio | SD of the log | distance to 1.15, in SDs | trials under 1.15 |
|---|---|---|---|---|---|
| S-D seed 1 | 77 | 1.36 | 0.17 | 1.0 | 17% |
| S-D seed 2 | 79 | 1.41 | 0.26 | 0.8 | 22% |
| S-D seed 3 | 120 | 1.39 | 0.20 | 1.0 | 18% |
| N3a (seed-3 end weights) | 32 | 1.42 | 0.18 | 1.2 | 6% |
| N3b (D1 -> GPi x2) | 32 | 1.53 | 0.21 | 1.4 | 9% |
| T4 (dt 0.025) | 16 | 1.42 | 0.20 | 1.1 | 19% |
Every run has the same distribution: mean ratio about 1.4, one SD above the threshold, so 15-20% of trials fall under
it by chance. That is the no-action rate, in the learning runs and at dt 0.025 alike (the "weaker at 0.025" result
is this same distribution on 16 trials). Counts of no-action on 16 or 32 trials cannot tell one setting from
another; the distance in SDs can. Your drive table says where the signal is lost: the relay halves differ by
3 Hz (5.5 / 1.9), and the relay's input to motor L5 is +0.15 / +0.05 beside -1.3 of basket inhibition.
**Aim: distance >= 2.2 SDs (under 1.5% no action by chance), premature 0, rest rates in range.**

**N3c / N3d (side by side, 5 threads each; seed-3 end weights, brain seed 3, 32 trials, dt 0.05, learning off;
run options, defaults untouched; ONE change each):**
- N3c: motor thalamocortical gain 3.0 (relay -> motor cortex only, as the existing option).
- N3d: cerebellar deep nuclei -> motor relay weight x1.5 (the relay's main excitation: a released half then fires
  higher; the held half stays under 0.43 of pallidal inhibition).
Report for each, and again for N3a / N3b with the same script: geometric mean ratio, SD of the log, distance to 1.15
in SDs; relay winner / other; motor winner / other; premature; rest L5, relay, D1, D2, GPi; and whether any
population leaves its range. Put the script in `brain/diag_scripts/readout_dprime.py` so every later probe prints it.
I choose the fix (one of N3b / N3c / N3d, or two together in a further probe) from that table.

### Finding 2: the acetylcholine and sleep tests may not be able to tell a pass from a fail
All valid points so far (one seed each, 2 s per half):
- CA1 theta ratio, waking: 3.6, 3.8, 4.1, 4.2, 4.3, 4.4, 4.5, 5.3, 6.4. With acetylcholine: 3.0, 3.9, 4.0, 4.0, 4.3,
  5.0, 5.3, 5.8, 6.1. The two sets overlap almost completely.
- Sleep ratio of spindle-band power: 1.42, 1.47 (HEAD), 1.59, 1.63, 1.66, 1.91, 2.5: all within reach of the 1.5 line;
  and "parallel loops off" passes with the waking power no lower than HEAD's (1.23 vs 1.18): my 03:05 reading of
  a shifted baseline does not hold for that break.
- The three passing commits (3543051, 42f73ea, 38c62c0) differ only in the brainstem cell: same wiring, same random
  streams, so they are ONE realisation seen three times. Every later commit changed the striatal fan-in and so
  redrew the network. The "regression" could be a redraw of noise. N6a cannot settle it for the same reason.

**N7 (heavy lane, next, before N3c/d if only one can run; otherwise alongside): seed scatter.** Unchanged tests, 4 s,
dt 0.05, re-calibrated stimuli, two runs side by side:
- HEAD: acetylcholine and sleep with brain seeds 2, 3, 4 (seed 1 is known).
- 38c62c0 in the bisect worktree: both tests with seeds 2 and 3 (seed 1 is known: both pass).
Table `brain/results/diag/N7_seeds.txt`: commit, seed, levels, theta first -> second (ratio), spindle wake -> sleep
(ratio), synchrony, bursts, verdict. A point counts only at a valid level (as in N1).
**Reading, fixed now, before any of these runs exists:**
- 38c62c0 passes both on all three seeds AND HEAD fails on all four: the regression is real. Then N6b is back on.
- 38c62c0 fails a test on any seed, OR HEAD passes a test on any seed: that single-seed test cannot decide. It is
  then re-powered, as the corpus-callosum test was: same quantities, same thresholds (theta up >= 1.3x; spindle
  power up >= 1.5x or synchrony up >= 1.2x; bursts up; level conditions on every seed), applied to the mean over
  seeds, with the number of seeds and the length of each half chosen from N7's scatter so that the standard error
  of the ratio is <= 10%, written down before HEAD is scored with it. The README then says the test was re-powered
  and why, and keeps the single-seed results. A re-powered test that fails stays a failure.
- Anything in between: report; I decide.
This is not a loosened criterion: thresholds stay; what changes is that the verdict stops depending on one draw.

### Order now
Finish N6a (no N6b). N7. N3c / N3d. N4. Still no model change on main.
(Stage 5 has the same weakness: at a true accuracy of 73-78% the 30-of-40 line is a coin flip, which is what seeds
1-3 showed. Finding 1's fix is what moves it away from the line; the criterion stays.)

## 19 Nov 2026, 03:05 (IST): N1 read. Both breaks come from the striatal settings. N6 added (after N3b, before N4)

Read: N1_bisect.txt (all points), CHECKPOINT 02:55. Good work on catching the invalid sleep levels.

**What N1 says.** Acetylcholine breaks at 7ca1d11 (cortex -> striatum x2 -> x1 and shared fan-in: striatal drive to
about a third). At that same commit the WAKING state moves: CA1 theta ratio 3.8 -> 6.4 before any stimulus, relay
spindle-band power 1.16 -> 1.57. Sleep (valid points) breaks at 2b7a51f (parallel loops, LAT_W 0.024, go x0.3,
thalamocortical 1.0), again with the waking relay power up (0.99 -> 1.20). So in both cases a striatal setting
changes what the thalamus and hippocampus do while awake, and the tests then measure a smaller change on top of a
shifted baseline. I will not guess the pathway (your chain through the non-motor channel and the mediodorsal
nucleus is plausible, and so are others). Two measurements decide it; neither changes the model.

**N6a: one factor at a time, at HEAD** (dt 0.05, two runs side by side, 5 threads each; run options only, defaults
untouched). Each run is the unchanged test with ONE setting put back:
| run | test | setting put back |
|---|---|---|
| 1 | sleep | parallel loops off |
| 2 | sleep | LAT_W 0.006 |
| 3 | sleep | go / thalamostriatal scale 1.0 (if TS_SCALE acts outside the task at all; if it does not, say so and skip) |
| 4 | sleep | motor thalamocortical 1.0 |
| 5 | acetylcholine | cortex -> striatum scale x2 (the 38c62c0 value), shared fan-in as now |
| 6 | acetylcholine | shared fan-in off, scale as now |
Report each like a bisect line. A setting "explains" a failure if the test passes with it put back.

**N6b: the state table.** For HEAD and for each N6a run that passes, over the waking half only: mean rate of every
population (as brain_rates.txt), and for CA3, CA1 and each relay nucleus separately (mediodorsal, motor, sensory):
theta ratio, spindle-band power, burst fraction; GPi rate per channel; D1 / D2 rate per channel. Then list every
population whose waking rate differs by more than 20% between HEAD and the passing variant. That list is the
pathway. Write `brain/results/diag/N6_state.txt`.

**Why this matters for the order of everything:** the stage-5 behaviour needs these striatal settings, so the fix
will not be a revert. It will be whatever makes the waking thalamus and hippocampus insensitive to them (most
likely on the pallidum -> relay or relay -> cortex side), and that is the same place the read-out is weak (N2).
So N3a's drive-by-source table and N6b may point at ONE change. Do not change anything until I have both.

**Order now:** finish the two sleep validation points; N3a; N3b; N6a; N6b; N4. Nothing merges to main.

**N5:** thank you for the correction (36 C; the fitted tau). Tau of 2-8 ms against 10-40 ms is a real finding: the
cells' resting conductance is several times too high. It is the first R1 item, not tonight's: lowering it changes
every cell's gain, so it is done per cell type with the cell, region and loop tests re-run. Two additions to the
scorecard, measurement only: (1) input resistance and tau targets for MOUSE spiny cells by layer beside the human
ones (same tables), since the interneuron targets are mouse; mark species on every row; (2) in SCORE.md, one line
per cell type: its `g_pas` (or leak), specific capacitance, and the Rm and tau these imply by themselves.

## 19 Nov 2026, 01:20 (IST): N1 is converging: finish it past 02:30; then N3; one question on N5

Read: N1_bisect.txt (5 points), CHECKPOINT 23:35 and 00:00.

1. **N1 so far.** The time step is not the cause (3543051 passes both at dt 0.05). Acetylcholine: good at 38c62c0
   (10 Nov, theta 3.8 -> 5.3), bad at 01328b2 (14 Nov, 4.4 -> 4.0): four model commits left (7ca1d11, ad4424c,
   24382c1, 01328b2). Sleep: still good at 963c69f (16 Nov, spindle 0.99 -> 2.13), bad at HEAD: nine left
   (28ecfa2 ... 1432212; the two callosal commits cancel). Separately, cortex synchrony jumps 0.71 -> 1.30 between
   01328b2 and 963c69f (no test fails on it, but note the commit when a point happens to show it).
2. **The 02:30 limit is lifted for N1**: run it to the first bad commit for both tests (at most 2 more points for
   acetylcholine, 4 for sleep). Acetylcholine first. Then N3a / N3b as written, then N4.
3. For each first bad commit write in CHECKPOINT.md: the diff in two lines, and the one quantity in that diff that
   reaches the failing structure (for acetylcholine: what changed in the input to CA3 / CA1 or in how the level acts
   on hippocampus; for sleep: what changed in the drive to the relay cells or the reticular nucleus). No fix.
4. **N5, one check before anyone reads the scorecard as a verdict on the cells:** it says the model runs at
   h.celsius 6.3 and that tau is about 3 ms in all six types. (a) Which .mod files use `celsius` or a q10 at all?
   List them. If none of the cortical channels do, the temperature is cosmetic and SCORE.md should say so; if some
   do, say which and what temperature their rate constants were written for. (b) How is tau measured (fit window,
   step size, at the soma)? A 3 ms membrane time constant means the resting conductance is 5-10 times too high, or
   the fit caught a fast charging phase. Show one fitted trace for l23. Measure only; change no cell.

## 18 Nov 2026, 23:25 (IST): N2 is done (I did it from the logs); N3 is replaced by a sharper pair of runs

Read first: the 22:10 entry below (tonight's order). This entry changes only N2 and N3.

**N2 result** (`brain/results/diag/N2_noaction.txt`; 50 no-action trials in the three learning runs):
striatum 2, pallidum 0, relay 21, motor cortex 26, unclassified 1. The striatum and the pallidum do their part on
almost every trial (D1 about 22 / 0 Hz, GPi about 25 / 68 Hz). What is weak is everything after:
| medians, winner / other | D1 | GPi | motor relay | motor cortex L5 halves |
|---|---|---|---|---|
| acted trials | 22 / 0 | 24 / 68 | 5.4 / 1.8 | 7.3 / 4.8 (ratio 1.45) |
| no-action trials | 21 / 1 | 26 / 66 | 4.6 / 3.2 | 7.0 / 6.8 (ratio 1.04) |
Reading: (a) the selected channel's GPi only falls to about 25 Hz (rest about 52), so its relay half reaches only
about 5 Hz; (b) the whole read-out hangs on a 3 Hz difference between relay halves; (c) on the failing trials the
NON-selected half is up (relay 3.2 instead of 1.8 under 66 Hz of pallidal inhibition; motor 6.8 instead of 4.8),
so something other than the pallidum drives it on those trials. No fix yet; two measurements first.

**N3 (replaces the old N3; heavy lane, after N1).** All with the seed-3 end weights (`sd_full_tc2_s3.npz`: the brain
with the most no-action trials), learning off, dt 0.05, 10 threads, seed 3:
1. N3a baseline: 32 trials. Per trial the usual line, plus for the response window, per relay half: rate, fraction
   of spikes in bursts (ISI < 5 ms after >= 100 ms silence, as the sleep test counts them), and the excitatory and
   inhibitory drive onto it by source (uS*Hz per cell, as the probe already prints for MSNs): GPi, reticular,
   motor cortex L6 / L5, cerebellar deep nuclei. Same for the two motor L5 halves by source (relay, L2/3, basket).
   Question to answer in one line: on no-action trials, what drives the non-selected relay half (rebound bursts
   under pallidal inhibition? cortical feedback? cerebellum?) and the non-selected motor half?
2. N3b, ONE change as a run option with default 1 (no default changes, so main's model is unchanged):
   direct-pathway gain, D1 -> GPi weight x2. 32 trials, same seed. Report GPi winner / other, relay winner / other,
   motor ratio, acted / correct / wrong / no action / premature, rest rates. Expectation to test: GPi of the
   selected channel falls under 10 Hz and the relay ratio rises above 5. If rest D1 / GPi leave their ranges, say so.
   This is a probe: nothing is merged, and basal_ganglia / basal_ganglia-thalamus / Parkinson would all have to be
   re-run before it could be.
Success line for any read-out fix (for later, three learned brains): no action <= 1 of 16 on each, premature 0,
motor follows the striatal winner >= 75%, rest rates in range, at dt 0.05 AND at 0.025.
I will choose between deeper pallidal pause, relay drive, and competition between the motor halves from N3a / N3b.

## 18 Nov 2026, 22:10 (IST): owner says "continue now". Phase 2 starts: close the five open items, then realism

STATUS goes back to CONTINUING. Version 1 stays as tagged. The order below runs tonight without waiting for me;
I read the logs about every 75 minutes. **Tonight is diagnosis only: no model file changes on main.** Every fix that
touches the one-sided brain costs three fresh learning runs (about 10 h), so all fixes are decided first, verified
by short probes one at a time, and then the three seeds are run ONCE on the combined model.
dt 0.05 everywhere tonight. `caffeinate -i` on every run. Nothing is installed into ~/neuro-env.

### N1 (heavy lane, first): find the commit that broke acetylcholine and sleep. One search serves both.
Facts: hippocampus.py, thalamus.py, neuromodulators.py and cells/modulator.py changed only in 3543051 (7 Nov, all
passing: theta 3.4 -> 5.8, spindle power 0.78 -> 1.57) and 38c62c0 (10 Nov). Yet today the WAKING state itself has
moved: theta ratio 4.5 before any stimulus (was 3.4), relay spindle-band power 1.18 (was 0.78), cortex synchrony
1.30 (was 0.75). So either 38c62c0 did it, or something upstream of hippocampus and thalamus did (cortex, the loops).
There are 22 model commits between 3543051 and HEAD.
1. `git worktree add ../brain-sim-bisect <commit>`; compile the mechanisms there; results stay in that worktree.
   A local edit or local commit inside this throwaway worktree is fine (dt, test stimulus); nothing goes to main.
2. At each point run `run_brain --test acetylcholine` and `--test sleep` side by side (5 threads each, dt 0.05).
   Stimulus: before 38c62c0 the original (+0.08 / -0.15 nA); from 38c62c0 on, +0.12 / -0.20. A point counts only
   if the level reached is within the verified range (acetylcholine 1.32-1.40; sleep mean <= 0.06); if not,
   adjust the stimulus at that commit with the brainstem-alone clamp table and say so.
3. Log per point, in `brain/results/diag/N1_bisect.txt` on main (one line per commit): levels; CA1 theta ratio
   first half -> second half; cortex L2/3; waking and sleeping relay spindle-band power; synchrony; bursts;
   verdict of each test by the unchanged criteria.
4. Order: (a) 3543051 itself at dt 0.05: it must pass both. If it does not, dt 0.05 is the cause: stop the search,
   re-run HEAD at dt 0.025 with the new stimulus, report. (b) the parent of 38c62c0 and 38c62c0. (c) then halve
   the remaining interval over the model commits (`git log 3543051..HEAD -- brain/regions brain/cells brain/mod
   brain/connectome.py brain/assembly.py brain/plasticity.py brain/world.py brain/config.json
   brain/neuromodulators.py`). The two tests may break at different commits: follow acetylcholine first, then
   sleep, reusing points already run.
5. Stop at the first bad commit for each test (or at 02:30, with the interval left). Write: the commit, its diff in
   two lines, the before / after numbers. **Do not fix.** I decide the fix from that.

### N2 (no compute, do it while N1's first runs compute): where do the no-action trials fail?
From the existing logs (sd_full_tc2.log, _s2.log, _s3.log, diag/T4_learned_dt025.log, diag/tc2.0_learned.log): every
trial line carries D1 a/b, GPi a/b, relay a/b, motor a/b. Example, seed 2 trial 2: D1 17/0, GPi 24/65, relay
3.0/1.1, motor 4.9/4.7 -> the striatum chose, the pallidum released, the relay followed weakly, motor cortex did
not (ratio 1.04 against RESP_RATIO 1.15). Classify every no-action trial by the first stage that fails:
- S: no striatal winner (winner D1 < 15 Hz, or less than twice the other);
- G: striatal winner but GPi of that channel not below the other by >= 30%;
- T: GPi released but the winner's relay half not above the other by >= 1.5x;
- M: relay follows (>= 1.5x) but the motor halves' ratio is under 1.15.
Table per run: counts of S / G / T / M, for trials 1-40 and after; and for acted vs no-action trials the median
relay rates (winner / other) and motor rates (winner / other). Write `brain/results/diag/N2_noaction.txt`.
This decides which single stage gets the fix (relay drive, relay -> motor gain, or competition between the motor
halves). Do not change anything yet.

### N3 (after N1; heavy lane): the learned brains, measured the same way
Three 16-trial runs, learning off, dt 0.05, 10 threads, one after another: weights from sd_full_tc2_pass.npz,
sd_full_tc2_s2_pass.npz and sd_full_tc2_s3.npz (end of run). Report acted / correct / wrong / no action and the
N2 classification of each no-action trial. This is the baseline every read-out probe will be compared with.

### N4 (branch `fix-onesided`, code now, runs after N3): the one-sided brain without the same-side loop
On a branch, not main: when only one side is built, `cross=True` pathways are not built (count on callosal ports
= 0); sensory `g_callosal` 8 back on (it then acts only in the two-sided brain). On that branch run: the count;
sensory_cortex region; the powered corpus-callosum test once; `run_brain --test stability` (two-sided, dt 0.05).
Also print the one-sided brain's cortical rates over 3 s with and without the loop (does removing 6600 weak
synapses move any population by more than 10%?). Report; do not merge. It merges together with the read-out fix
and whatever N1 leads to, just before the three fresh seeds.

### N5 (dev lane, worktree `../brain-sim-realism`, branch `realism`, 1-2 threads, any time): R0, the scorecard
As in PLAN.md "Realism programme" R0: `brain/realism/targets.py`, `measure_cell.py`, `score.py`, first for the
four cortical pyramidal / stellate cell types. Every target row carries its source (database, record or query,
species, temperature, the date read) and only values actually opened and read: no numbers from memory. Its own
venv for allensdk or plain HTTP; never pip into ~/neuro-env. It measures; it changes no cell. Output:
`brain/realism/SCORE.md` with model value, target range, in / out, per feature.

### Rules that stay
Never loosen a criterion. One change per experiment. A failing result is written as failing. CHECKPOINT.md first
line always says what is running and since when. If a step cannot be done as written, say why in CHECKPOINT.md and
go to the next step instead of waiting.

## 18 Nov 2026, 15:58 (IST): T4 and the revert read; two README wording points; nothing to re-run

Read: CHECKPOINT 15:45, T4_learned_dt025.log, bd69fc5, the README "Version 1" section, seed 2 to trial 7.

1. The revert was the right call, and my reading of the code at 14:55 was wrong: I took "cross" pathways to be absent
   in a one-sided brain; they resolve to the same side (6600 synapses). Thank you for counting. Stage 5 stands on g 1.
2. README, stage-5 row "learned brain, 16 trials, dt 0.025": give the whole result, not only the favourable part.
   Write: "12 of 16 correct (acted 13: 12 correct, 1 wrong; no action 3); at dt 0.05 the same weights gave 16 of 16.
   The probe's own gate lines are out at 0.025 (no action 19% against < 15%; resting D1 2.88 Hz against < 2)."
   Verdict cell: "holds, weaker" (not PASS: this check has no criterion of its own, and its gate lines failed).
3. README, Simplifications: add "in the one-sided brain the cross-hemisphere (callosal) pathways connect each cortical
   area's layer 2/3 to itself (6600 synapses): an extra same-side loop that the two-sided brain does not have". It is
   part of the model that passed stage 5, so it belongs with the simplifications, not only under the open items.
4. Seeds 2 and 3: unchanged. Fill SEED2 / SEED3 with the verdict and the counts for trials 1-40, 41-80 (and 61-120 if
   the run goes on), whatever they are. A seed that fails is written as FAIL with its numbers; stage 5 is then
   "1 of 3 seeds" or "2 of 3 seeds" in the first line of the section, and the tag is v1-18nov.
5. Not today (first items after v1): one-sided build without the same-side callosal loop (needs a fresh S-D); the
   acetylcholine theta loss; the sleep spindle ratio; the no-action rate at dt 0.025.

## 18 Nov 2026, 14:55 (IST): the callosal change (fb96b50): what it does and does not invalidate

Read: fb96b50, cortex.py lines 99-104, connectome.py 68-72, T3_cal_*.log, the running powered test, T4 at 60%.

1. **Stage 5 is not touched, on one condition you must confirm in one line.** `g_callosal` only scales the two
   `callosal` ports, and those are fed only by the `cross=True` projections from the other hemisphere. A one-sided
   brain has no other hemisphere, so S-D seed 1, T4 (running, started before the commit) and T5 see the same model
   as before. Confirm by counting: build the one-sided brain as run_task does and print the number of synapses on
   `callosal` ports. Write the number in CHECKPOINT.md.
   - 0: carry on; no fresh S-D for seed 1; T5 runs on the current code.
   - not 0: stage 5 has priority. Revert sensory `g_callosal` to 1 before T5 (one commit), the callosum becomes an
     open item, and nothing else changes today.
2. **The two-sided whole-brain results are from before this change.** If the powered test passes and 8 stays:
   after T4 ends and before T5 starts, run `run_brain --test stability` once on the current code (dt 0.05, 10
   threads, about 40 min). It must pass with every population in range; if it fails, revert `g_callosal` to 1 and
   list the callosum as open. Parkinson, acetylcholine and sleep are not re-run today: in the README table mark
   them "run before the callosal change (fb96b50)". If T5 is under way and the machine is free after 22:15, a
   Parkinson re-run at dt 0.05 is the first T6 item.
3. **The calibration was not monotonic** (0.039 at 2, 0.035 at 4, 0.090 at 8, one seed, SE about 0.02), so 2 and 4
   are indistinguishable from each other and 8 is the only clear step. That is acceptable for choosing a value; the
   powered test decides. No second calibration, whatever it shows. Powered FAIL -> revert to 1, open item.
4. If the powered test passes: sensory_cortex region test and cortex-thalamus loop once each, as in the 13:25 entry.
   (The region test alone has no callosal input either, so it is a formality; run it anyway, it is short.)
5. T5 still starts by 18:30 at the latest, seeds 2 then 3, 10 threads, dt 0.05. If point 2's stability run would
   push T5 past 18:30, start T5 on time and run stability after it instead.

## 18 Nov 2026, 13:35 (IST): viewer restyled (no model change, nothing to re-run)

- `brain/viewer/index.html` was replaced again (owner asked for Apple's Human Interface Guidelines as the design
  reference). Same data, same files it reads, same `live.py`; only the page's look and controls changed: a bottom
  playback toolbar (pause, progress, options, inspector), switches in an options popover, system fonts and colours.
- It is not a model path, so no run is affected. Commit it with the next checkpoint commit
  (`git add brain/viewer/index.html`); no README change needed beyond one clause: "controls follow Apple's HIG".
- T1 recording received (replay/sd_learned): it is now the replay in the published viewer. Thank you; nothing more
  needed for T1. Parkinson PASS noted. Today's plan (13:25 entry below) is unchanged.

## 18 Nov 2026, 13:25 (IST): the owner wants the project closed TODAY. Version 1 ships tonight. This entry sets the order and overrides the sequencing of 13:15 and 12:55 where they differ.

What "closed today" means (the realism programme, R1 onwards, is not part of today):
1. Every test of stages 1-4 run on the final setting, each with its verdict: PASS, or FAIL with the measured numbers
   and the reason. No criterion is changed and no failing test is called passing.
2. Stage 5: seed 1 (passed), the 16-trial check of the learned brain at dt 0.025, seeds 2 and 3.
3. Viewer committed (review 12:55, point 2) and the recording of four learned trials.
4. README: a section "Version 1 (18 Nov 2026)": one table of all tests with verdict and time step, what made stage 5
   pass (items 22-26 in four lines), the simplifications, the open items. Tag `v1-stages-1-5` if everything passed,
   otherwise `v1-18nov` with the open items listed in the tag message.
5. Stretch, development lane only, and only while a heavy run needs no attention: the cell scorecard baseline (R0)
   for the cortical cell types. No model file changes today.

Status as I read it at 13:00: run_all 37/38 (callosum FAIL: with-minus-without correlation +0.014, 0.7 SE, needs 3 SE);
stability PASS; acetylcholine FAIL; sleep FAIL; Parkinson ends about 13:20.

Heavy lane, in this order. Everything at dt 0.05 unless stated, so that it fits the day; say the step in every result.
- T1 (10 min): the recording, `BRAIN_LIVE_RECORD=replay/sd_learned`, four learned trials (review 12:55, point 3).
- T2 (about 1.3 h): the brainstem clamp table (minutes), then acetylcholine and sleep side by side with the
  re-calibrated steps (review 10:55 and 12:55). Both PASS: done. A FAIL at the verified level (acetylcholine >= 1.35,
  sleep mean <= 0.06): no second attempt today; it becomes an open item with the numbers of both halves.
- T3 (1.5 h at most): callosum. One calibration of `g_callosal` on one seed (with and without the callosum, 10 s
  each): the smallest factor of 2 / 4 / 8 that lifts the with-minus-without correlation clearly (aim: three times the
  0.02 SE of today's run) while every layer stays in range and the correlation stays under 0.6. Then the powered test
  once, plus the sensory_cortex region test and cortex-thalamus (they cover the cortex module). Not there after one
  round: open item, with the three numbers. The one-sided learning run does not use this pathway, so S-D stands
  either way.
- T4 (about 1 h): the 16-trial check of the learned brain at dt 0.025 (weights of sd_full_tc2, learning off).
- T5 (about 4.6 h): S-D seeds 2 and 3, 10 threads, one after the other, dt 0.05. Start them by 18:30 at the latest:
  if T3 or T4 is not finished by then, start the seeds anyway and finish the rest afterwards. Each seed is reported
  as it ends (blocks, no-action counts, weights). A failed seed is reported as failed; the setting is not touched.
- Parkinson, when it ends: PASS: done. FAIL: compare with the last PASS file. If the cause is the test's stimulus
  (as for acetylcholine), re-calibrate and rerun once in a gap. If it is in the basal ganglia setting: open item;
  nothing in that setting changes today, because that would void S-D.
- T6, if the day still has room after the seeds, otherwise overnight: the 0.025 confirmations of whatever was decided
  at 0.05 (acetylcholine, sleep, callosum).

Not today: the thread benchmark, profiling, CoreNEURON, R1 and everything after it.
Do not `pip install` anything into ~/neuro-env today (allensdk would pull other numpy and pandas versions under the
running jobs). For R0 use a separate venv, or fetch the Allen table over HTTP and keep the raw file.

23:00 IST: start no new run. Write the README section and the checkpoint table, commit, tag. Whatever is still
running is listed as running, with its expected end.

One rule for the whole day: when a heavy run starts, do not wait for it. Go to the next thing that needs no cores
(the README table, the scorecard), and come back when it ends.

## 18 Nov 2026, 13:15 (IST): the owner's answer: this Mac only, as quick as possible. Two lanes from now.

PLAN.md, new subsection "Pace: as quick as possible" (end of the file) is the rule set. In short:

Heavy lane (the cores, on `main`), in this order once Parkinson and the callosum test end:
1. The recording of review 12:55, point 3 (10 min).
2. Thread benchmark (PLAN, pace 3a; 20 min, machine otherwise idle).
3. Acetylcholine and sleep with the re-calibrated steps (review 12:55, point 1), side by side, at dt 0.05: this is
   the run that decides. PASS -> their 0.025 confirmation goes into tonight's queue. FAIL -> as review 12:55 says.
4. The callosal fix and its tests; the 16-trial check of the learned brain at dt 0.025.
5. Tonight: S-D seeds 2 and 3 (10 threads, one after the other), then the 0.025 confirmations. Tag
   `v1-stages-1-5` when all of it has passed.

Development lane (starts now, does not wait for any of the above): `git worktree add ../brain-sim-realism -b realism`.
1. R0 for cells: targets from the Allen Cell Types Database through allensdk for the cortical types and from the
   NeuroElectro curated table for the others (PLAN, pace 5), measure_cell.py, score.py, first cell scorecard.
2. R1a: four neuromodulator cell types. Then R1b: the worst rows of the scorecard.
3. Profile (pace 3b) when the heavy lane has a gap.
Nothing from this lane is merged into `main` before the tag, and nothing in it needs the heavy lane's cores.

Two reminders so that neither lane stalls: read REVIEW.md after every run as before; and when a heavy run starts,
go back to the development lane instead of waiting for it.

## 18 Nov 2026, 12:55 (IST): owner's new goal (realism) and a 3D viewer; sleep FAIL read. S-E still comes first.

### 1. S-E: the sleep test (se_run_brain.out against the 7 Nov result in git)

Now:          level 0.19; cortex synchrony 1.33 -> 1.28; relay spindle-band power 1.15 -> 1.52 (x1.32, needs x1.5); bursts 0.01 -> 0.38.
7 Nov (PASS): level 0.05; cortex synchrony 0.75 -> 0.66; relay spindle-band power 0.78 -> 1.57 (x2.0);              bursts 0.02 -> 0.46.
Two differences. (a) The -0.15 nA step no longer silences the noradrenaline and acetylcholine cells (0.19, was 0.05):
the same 10 Nov modulator-cell change as in the acetylcholine test. (b) The waking relay has more spindle-band power
than it had (1.15, was 0.78). (a) is a stimulus matter, (b) would be a model matter. Settle (a) first:
- Add to the brainstem-only table of review 10:55: noradrenaline and acetylcholine level for -0.15 / -0.20 / -0.30 /
  -0.40 nA. Use the smallest step that brings their mean level to <= 0.06 (the level of the verified test). Criteria
  unchanged; say so in the README as for acetylcholine.
- Rerun acetylcholine and sleep side by side (5 threads each).
- Sleep still FAIL at level <= 0.06: WAITING, with the waking half next to the 7 Nov file (sensory relay rate, burst
  fraction, spindle-band power; reticular rate; sensory L6 and L2/3 rates). Do not change the thalamus or the sensory
  cortex for this without a review: stage 5 stands on both.
- Parkinson: when it ends, the numbers in full. If FAIL, compare with the last PASS file first (review 10:55, point 4).

### 2. The viewer is now 3D, on a real brain surface (owner's request). Four files from the strategy chat; none is a model file

- `brain/viewer/index.html`: rewritten. WebGL, no libraries, same feed files, same server (live_view.py untouched).
- `brain/viewer/anatomy.js` (new, 0.5 MB of data, do not open it in an editor): the real surface. Cortex of both
  hemispheres = FreeSurfer's fsaverage5 pial surface with its sulcal depth; every vertex carries the model area it
  belongs to (prefrontal / motor = precentral gyrus / sensory = postcentral gyrus / association), taken from the
  Desikan-Killiany gyri. Cerebellum and brainstem = a surface derived from the MNI ICBM152 template.
- `brain/viewer/ANATOMY-LICENSES.txt` (new): sources, what was changed, and the licence terms that must travel with
  the data. Keep it beside anatomy.js.
- Cortical and cerebellar cells sit on and under these surfaces, placed by index, so a column, a channel and each
  motor half are separate patches. The deep nuclei sit at approximate standard-space positions. Checked here in a
  headless browser with the S-D feed files (whole brain, single regions, no feed).
- `brain/live.py`: two optional settings, default behaviour unchanged: `BRAIN_LIVE_RECORD=replay/<name>` keeps every
  frame of a run in brain/results/replay/<name>/ (meta.json, frames.jsonl, learn.json); `BRAIN_LIVE_KEEP_MS` changes
  the 600 ms window of frames.json. Checked here with stand-in regions (no NEURON on this side): if the next run
  prints "[live feed switched off ...]" or "[live recording stopped ...]", tell me the line.
- Please commit the four files ("Live viewer in 3D on a real brain surface; optional run recording") and replace the
  viewer paragraph of the README with:

  Live viewer (3D). `python brain/live_view.py` opens a page that draws the cells of whatever is running, as it runs,
  inside a real brain surface (an averaged human cortex with its folds, the cerebellum and the brainstem; sources
  and licences in brain/viewer/ANATOMY-LICENSES.txt). Cortical cells lie under the surface of their own area:
  prefrontal, motor (precentral gyrus), sensory (postcentral gyrus), association; the deep nuclei sit inside at
  approximate places. Cells are placed by their index, so a cortical column, a basal-ganglia channel and each half of
  motor cortex are separate patches; point at a cell to see what it is. Drag to turn, scroll or pinch to zoom,
  shift-drag to move; buttons for connections, names, surface, colour by region, slow turning, pause and three
  fixed views. To keep a whole run for a replay: `BRAIN_LIVE_RECORD=replay/<name>`.
- For R2c of the realism programme this is the atlas to start from: the model's own cell positions should come from
  the same surfaces (standard MNI space, mm), so that delays follow real distances and the viewer shows the model's
  own coordinates.

### 3. One short recording for the published 3D replay (about 10 minutes of the Mac; do it before starting the two reruns)

Four trials of the learned brain, recorded whole: learning off, the weights of sd_full_tc2 imposed, the world giving
stimulus, go cue and outcome as in the task (the dopamine response to reward must be in it), one-sided brain, dt 0.05,
with `BRAIN_LIVE_RECORD=replay/sd_learned`. Use whichever script does this with the least new code (probe_decision
--load-ckpt if it delivers the outcome, otherwise run_task --no-learning with the checkpoint weights imposed).
Then check that brain/results/replay/sd_learned/ holds meta.json, frames.jsonl and learn.json, and write in the
checkpoint the four trials (stimulus, action, outcome, start time of each). I build the replay from those files.

### 4. The owner's goal from today: PLAN.md, new last section "Realism programme"

"My aim is to make a hyper-realistic model of the brain. Do whatever is necessary to achieve that goal."
Order: S-E to the end (this review and 10:55) -> tag `v1-stages-1-5` -> R0 (the realism scorecard) -> R1 ...
- Nothing in the model changes for the programme before the tag.
- While a long run computes and nothing else is waiting: write R0's code (`brain/realism/`, new folder, no model
  file): targets.py, measure_cell.py, score.py as PLAN describes. Single-cell protocols take seconds on one core.
- Targets: only values whose source you opened and found the number in (PLAN, rule 3). Start with the four
  neuromodulator cell types and the cortical cells; list what you could not verify as unverified. I audit the sources.

### 5. Before the tag: two more seeds of S-D (the pass so far is one seed)

Seed 1 passed at trial 77 with 30 of the first 40 already correct, so one seed is not yet evidence of a robust
setting, and the paper needs three for any full-brain result. When the S-E reruns and the callosal fix are done:
seeds 2 and 3, fresh and naive, same setting, same rule (pass-at-80, else 120), dt 0.05, one after the other at
10 threads (the thread count of seed 1: reported full-brain runs keep one thread count; best overnight). Report each
seed's blocks, no-action counts and weights. Three of three pass: tag. Otherwise
WAITING with the failing seed's last 40 trial lines; the setting is not changed on one failed seed without a review.

## 18 Nov 2026, 10:55 (IST): S-E: acetylcholine test FAIL read. Cause is the 10 Nov modulator-cell change, not the S-D setting.

se_run_brain.out: acetylcholine level 1.28 (needs > 1.3), CA1 theta 4.0 -> 4.5 (needs x1.3), cortex 9.5 -> 9.3.
Last PASS (7 Nov, 3543051): level 1.35, theta 3.4 -> 5.8. Between the two, cells/modulator.py gained napi + km
(10 Nov, 38c62c0, the dopamine depolarisation-block fix). The cell is shared by all four groups, so the test's
0.08 nA step now raises the acetylcholine cells less (M-current pulls them back): the stimulus falls short of the
level the test was verified at. Nothing in the BG / thalamocortical setting touches this.

Do (alongside the running tests, no waiting):
1. Brainstem region alone (seconds): acetylcholine level in the second half for clamp 0.08 / 0.10 / 0.12 / 0.16 nA.
   Table in the checkpoint.
2. In t_acetylcholine, use the smallest of those amplitudes that gives level >= 1.35 (the level of the verified
   test). The three criteria stay exactly as they are (level > 1.3, theta x1.3, cortex not less responsive).
   Say so in the README: "stimulus re-calibrated after the modulator cell gained napi + km; criteria unchanged".
3. Rerun run_brain --test acetylcholine (dt 0.025).
   - PASS: done.
   - Level >= 1.35 but theta still < x1.3: that is a real loss of the hippocampal response, not a stimulus matter.
     Do NOT raise the clamp further. WAITING with: CA1 / CA3 / dentate rates and theta ratio in both halves, and
     the same numbers from the 7 Nov result file if kept (baseline theta is now 4.0 vs 3.4, cortex L2/3 9.5 vs 13.6).
   - No amplitude up to 0.16 reaches 1.35: WAITING with the table (then the fix is per-group km in brainstem.py).
4. Sleep and Parkinson: if either fails, same method first: compare with the last PASS file in git
   (git log -- brain/results/brain_sleep.txt etc.), name what changed in between, report before changing anything.
   The Parkinson test is the one that could be touched by PARALLEL_LOOPS / LAT_W x4: report its numbers in full.
5. Callosum: as planned (g_callosal in the cortex module; then sensory_cortex region, cortex-thalamus, callosum, and a
   16-trial learned-weights probe to confirm the sensory contrast and the decision are intact).

## 18 Nov 2026, 02:55 (IST): S-D at trial 87 read. The striatum has learned the task; the misses are motor read-out. Rules for when it ends.

From sd_full.log, trials 41-80: correct 27, wrong 1, no action 12. Of the trials with an action, 27/28 (96%) correct.
On every no-action trial the striatum chose the right action cleanly (D1 0/23, 0/22, 16/1; GPi 68/24), and motor
cortex did not carry it past 1.15 (motor 5.6/5.5, 4.2/4.6). Weights A1 1.31 / A2 0.49 / B1 0.46 / B2 1.67.
So the pass-at-80 miss (27/40 = 67.5%) is the 30% no-action rate, not learning. Trials 81-87 are 7/7. Let it run to 120.

When S-D ends (no waiting for me):
- pass120: go to S-E as planned.
- Not passed, with the same picture (acted trials >= 90% correct, no action > 15%): the one change is the
  thalamocortical gain (lowered to 1.0 on 16 Nov for synchrony).
  1. Two probes side by side, 5 threads, dt 0.05, 16 trials, NO learning, weights loaded from the S-D checkpoint
     (brain/results/ckpt/sd_full.npz): tc 1.5 and tc 2.0. Report no action, premature, correct of acted, motor ratio.
  2. Take the lower tc that gives no action < 15% with premature 0. Then the official run is a FRESH naive S-D with
     that tc (120 max, pass-at-80, dt 0.05), not a resumed one: the pass must come from one setting start to finish.
     Rerun the motor-loops and cortex-thalamus tests with that tc first (they cover it).
  3. If neither tc gets no action < 15%: WAITING with the motor L5 half rates and relay rates on no-action trials
     for action 1 and action 2 separately (B / action 2 trials miss more often: 9 of the 12).
- Any other failure picture (wrong actions returning, weights collapsing, one action > 75%): WAITING with the last 40
  trial lines.
- Keep the S-D log, checkpoint and summary under a name that will not be overwritten (sd_full_tc1).

## 17 Nov 2026, 23:30 (IST): P4/P5 read: the loop-gain reading is confirmed. What is left is downstream of the striatum.

Read P4_lat3.log trial lines. The striatum now decides on 15 of 16 trials (16/1, 2/15, 15/1, 1/14; GPi 25/64, 62/28),
rest is 0.87 / 0.92, no lock-in. Good work on the dt option and the S-D batch script.

The 7 no-action trials are not striatal failures: D1 15/1 -> GPi 31/65 -> relay 10.3/9.2 -> motor 8.5/7.8;
D1 15/2 -> relay 1.8/0.5 -> motor 4.5/4.0; D1 1/14 -> motor 4.4/4.5. The relay or motor cortex does not carry a clean
striatal decision past the 1.15 ratio. Go x0.3 (running) raises the winner and deepens the GPi dip, so it may fix it;
keep it running.

When the two go x0.3 probes end (no waiting for me):
- Either passes: as before (write setting, 3 tests, S-D at dt 0.05; x3 preferred).
- Clean striatal winners (ratio >= 3) on >= 13/16 but no action still >= 15%: the remaining lever is the
  thalamocortical gain, which we lowered to 1.0 for synchrony. Run two probes side by side with the better lateral
  (fewer no-action; x3 on a tie), go as in the better probe: --tc 1.5 and --tc 2.0. Pass -> S-D at once. If tc 2.0
  brings premature actions back, take 1.5.
- If no action is between 15% and 25% with everything else in range in any probe: start S-D with that setting
  anyway (no-action trials give no feedback and cost only time; learning strengthens the winning channel's drive,
  which is what closes this gap). Record it as "gate at 15-25% no action, S-D started" so the pass is judged on S-D.
- Rest > 2 Hz at go x0.3: prefer the go x0.25 setting with the tc change.

## 17 Nov 2026, 21:10 (IST): P1/P2 read. Third channel is out; the tie is a loop-gain problem. Stop P3; run lateral x3 / x4 under parallel loops at dt 0.05.

Read P1_parallel.log and P2_parallel_go025.log (trial lines and tables), not the summary.

What held: inhibition from the non-motor channel is 0.000; k = 0.075 per Hz. Rest in P1 is fine (1.27 / 1.07).
What I got wrong: I predicted that removing it would let a winner emerge. It did not (D1 9/5, 8/8, 11/11, 10/10).
My step 5 (go x0.3) was also wrong: stop P3 now. Reason below; go x0.25 already puts rest out (2.17 / 2.28).

Why the channels tie (numbers from your tables):
- Excitation onto both action channels is the same to 1-2% (2.10 / 2.09): 80% of it is the go cue, which is common.
  Naive weights give no stimulus preference, by design. So the split must come from the competition itself.
- Competition gain: go 0.2 -> 0.25 raised excitation by 0.45 and inhibition by 0.17, and D1 by about 2.4 Hz
  (6.7 -> 9.1): slope about 8.6 Hz per uS*Hz net. Loop gain = slope x k = 8.6 x 0.075 = 0.64. Below 1, a small
  difference between the channels shrinks instead of growing. Raising the go cue raises both channels and does not
  change the gain. That is why every drive-level change (go, ctx, homeostasis) has tied.
- The downstream chain is fine: the one trial with a split (P2, D1 15/4) gave GPi 29/58, relay 7.7/5.1,
  motor 7.6/5.2 (ratio 1.46). The striatal split is the only missing piece.
- Lateral x2 / x3 could not work before parallel loops, because it also multiplied the non-motor channel's 19-22 Hz
  onto both action channels. That objection is gone now.

Do now (no waiting):
1. Stop P3. Add a dt option to probe_decision / run_task (dt 0.05 passes all 22 cells, 9 regions and the 6 loops
   finished so far in ../brain-sim-dt05; use 0.05 for probes and S-D; the passing setting gets one 16-trial
   confirmation at dt 0.025 during S-E).
2. Two probes side by side, 5 threads each, 16 trials, full brain, tc 1.0, naive, parallel loops, go x0.25, dt 0.05:
   - P4: --lateral 3   (LAT_W 0.018, predicted gain ~1.9)
   - P5: --lateral 4   (LAT_W 0.024, predicted gain ~2.6)
   Go x0.25 because an uninhibited winner at go 0.2 would reach only ~11 Hz; at 0.25 about 15. The stronger
   lateral inhibition should also bring rest back under 2 Hz (rest inhibition x3-4).
3. Early stop: after 8 trials, a probe with no action on 5 or more of 8 is stopped; do not wait for 16.
4. Report per probe: the acceptance line, action 1 / action 2 counts, and the D1 pair on every trial.

Decision rules:
- A probe passes (no action < 15%, premature 0, rest < 2, winner >= 15, motor follows >= 75%, neither action > 75%):
  write the setting into the model (PARALLEL_LOOPS on, LAT_W, TS_SCALE), rerun basal_ganglia region +
  BG-thalamus + motor-loops tests, start S-D at once (pass-at-80, dt 0.05). If both pass, take x3.
- Clean winners but one action > 75%: start S-D anyway with that setting (the wrong-action penalty and learning
  are the remedy for a naive bias; the bench showed this); note the bias in the checkpoint.
- Winner clean (ratio >= 3) but < 15 Hz: go x0.3 with the same lateral, once.
- Still tied at x4 (D1 pairs within 1.5x on most trials): do not go higher. Write WAITING with the D1 pairs and the
  window inhibition table; I will then look at the timing of the race (first 50 ms) rather than its strength.
- Winner persists into the next trial's rest (rest D1 of one channel > 5 Hz): that is the Step 2c lock-in; report it.

## 17 Nov 2026, 18:20 (IST): RETHINK (owner asked). Stop the sweeps: the full brain's problem is a third channel. Closed-loop tests only from here.

I went back to the raw logs (rec_full_base.log, rec_full_tc1.log, rec_reduced_base.log, motor_follow_tc1.log)
instead of the summaries. Three of my own decisions were wrong, and one fact was sitting in your drive tables.

**The fact.** The D1 -> D1 inhibition onto an action channel, per Hz of the channel that sends it, is
0.079 uS*Hz/Hz. Reduced loop, response window, A trials: 0.360 onto action 1 (action 2 fires 4.9 Hz) and 0.770
onto action 2 (action 1 fires 10.1 Hz): explained by the other action channel alone. Rest: 0.046 at 0.6 Hz. Fits.
Full brain: each action channel receives 0.97-1.04 while the two action channels fire about 5 Hz each, which is
worth about 0.4. The other ~0.6 has one possible source: **channel 1 of the code, the non-motor
(prefrontal / association) channel.** Solving the four window equations (A and B, each action channel) gives
its D1 rate as 7.4, 7.5, 8.1, 8.1 Hz in the response window, and the rest tables give 3.1 Hz at rest (3.8 at
tc 1.0, where it supplies 0.30 of the 0.38 rest inhibition). So in the full brain the non-motor channel is the
most active of the three on every trial, it wins or half-wins the go-cue race, and it holds both action
channels down. It is never printed (trial lines show channels 0 and 2 only). This is the "weak winner", the
"ties", the 11 Nov "neither channel responds", and why more cortex made things worse (it feeds that channel
too). The replay recordings contain the same channel, so every replay sweep since 16 Nov measured this and
not the gate. In the reduced loop that channel has no cortical input and is silent, which is why the reduced
loop acts (10/16) and the full brain does not.

Two more things in the same logs:
- With the bench-learned weights imposed (motor_follow_tc1) the full brain's striatum already picks the right
  channel on about 14 of 16 trials (B: D1 2/8-10 every time; A: 5-9 / 2-3), at 5-10 Hz. The decision reads the
  weights in the brain. It is being suppressed, so GPi only reaches 0.65-0.70 and the action fails.
- The excitatory drive onto the action channels in the window is the same in the full brain and the reduced
  loop (2.18 vs 2.17). Without the third channel's inhibition the full brain should sit where the reduced
  loop sits (D1 about 10 vs 5).

**Why it is a wiring error, not a tuning problem.** In the brain the motor loop and the associative loop are
separate, parallel circuits: different striatal territories, MSN collaterals are local, and prefrontal cortex
projects to the associative striatum, not the motor striatum. I wired them into one competition
(basal_ganglia.py line 158: `others` = every other channel; connectome: prefrontal L5 -> ch0 and ch2).

**My method errors, corrected from now:** (1) the bench and the replay were judges; they are open loop and
disagree with the brain (replay 98% no action where the brain itself gave 69%; reduced 90% vs 37%). Judge
only in the closed loop. (2) Mechanisms were added to a decision with no margin. No new mechanism unless a
closed-loop probe shows a specific need. (3) Dropping the reduced loop hid that the two circuits differ by
exactly this channel.

**Do now, in this order.**

0. Stop the lateral sweep (stronger D1 -> D1 inhibition strengthens the third channel's hold; it cannot help).
   Keep the logs. No more bench or replay sessions as judges; the bench stays for unit checks of the learning rule.
1. Print every channel. Trial lines and probe tables in probe_decision.py, run_task.py (choice_trace) and the
   bench: D1 and GPi for action 1 / action 2 / non-motor, the non-motor channel's rest rate, and in the
   inhibition table the source channel of the D1 -> D1 inhibition. Nothing in the decision path may be summarised away.
2. `parallel_loops` switch in the model (off by default until accepted, so the region and loop tests are
   untouched for now):
   a. D1 -> D1 between-channel inhibition only between the two action channels (0 <-> 2); none to or from
      channel 1.
   c. connectome: prefrontal L5 -> channel 1 only (drop prefrontal -> ch0 and -> ch2; hyperdirect unchanged).
      The shared fan-in of the action-channel MSNs then splits between motor and sensory L5, as in the
      reduced loop (more of the stimulus, less of the most synchronous input).
   (Leave the go cue reaching all channels: once channel 1 cannot inhibit the action channels its firing at
   the cue is harmless. One change less.)
3. Two full-brain probes side by side (probe_decision, 16 trials, no learning, naive weights, tc 1.0,
   4 threads each): P1 = parallel loops (a + c); P2 = the same with go cue x0.25 (margin; the go cue is quiet
   at rest, so it adds drive in the window only). Report for each: the in-brain gate acceptance list, all three
   channels, the inhibition table by source, motor-follow, action 1 / 2 split.
   What I expect if the reading is right: inhibition onto the action channels about 0.079 x the other action
   channel's rate and nothing from channel 1; winner D1 at reduced-loop level or better in P1 (about 10 vs 5,
   acting on about 60%), higher in P2. If the inhibition does not drop, the reading is wrong: stop and report.
4. On the remaining 2 cores, beside the probes: can the time step go from 0.025 to 0.05 ms (halves every run)?
   Run the cell tests, then run_all (regions, then loops) at dt 0.05, results in a separate folder. Adopt 0.05
   only if every test that passes at 0.025 passes at 0.05 with nothing retuned; any failure -> drop the idea for
   good and note it. If adopted, everything from the next probe on runs at 0.05 and S-E verifies at 0.05. (The
   owner may veto this; it is a numerics change, so the tests are the gate.)
5. After the probes, without waiting for me:
   - a probe passes the in-brain acceptance (no action < 15%, premature 0, rest D1 / D2 < 2 Hz, winner D1
     >= 15 Hz, motor follows >= 75%) and both actions occur (neither above 75% of acted trials): write that
     setting into the model, switch parallel_loops on, re-run the basal_ganglia region test and the
     basal_ganglia-thalamus and motor-loops loop tests (minutes), then **start S-D at once** (full one-sided
     brain, learning from naive weights, no-feedback-on-no-action rule, covariance x2, pass-at-80, checkpoints,
     early warning at 20 / 40, live feed on, all 10 threads).
   - acts but one action takes more than 75%: that is a channel bias (the steep gate turns a few percent of
     drive asymmetry into a 2:1 rate asymmetry; the reduced loop does it too, always action 1, because motor
     half 0 drives its channel 0.25 vs 0.185). Use the homeostasis you built, cycle target, in the brain
     (rest is quiet now, so the target is met in the window): settle about 14 full trials without reward,
     16-trial check, then S-D with the slow homeostasis on.
   - winner still below 12 Hz in P2: go x0.3 once, then stop and report.
   - motor cortex does not follow a clean striatal winner (>= 15 Hz): tc 1.5 once.
6. S-E follows S-D as planned, on the same code and time step.

Any result that contradicts the reading above: STATUS WAITING with the tables; do not improvise a new mechanism.

## 17 Nov 2026, 16:00 (IST): read the trial lines: the drive is there, the channels tie. Test the competition.

I read the replay logs (psy_rt_*, psy_hn_c0). Three things stand out, and they change what to test next.

1. **The total D1 drive is already adequate; the two channels are not separating.** Typical no-action trials on
   the brain's input: D1 8.3/7.6, 11.8/10.7, 10.7/10.4, 8.4/8.3 Hz, with GPi falling to 0.63-0.70 of its pre-cue
   rate (the action needs < 0.6). The sum is 16-22 Hz, the same total as a clean bench decision (2/19.7), but
   split evenly. When one channel does get ahead (17.7/4.4, 22.2/5.8) the action follows.
2. **So a rate target cannot fix it.** The window target (mean 9.77 Hz over the action-channel D1 cells) is met
   equally by a win (18/1.5) and by a tie (9.8/9.8); psy_hn_c0 after settling shows exactly that (8.4/8.3,
   7.7/10.4, none). Homeostasis sets the total; something else has to split it. Keep the window-target
   homeostasis as built (it is still the right guard against the 7 vs 11 Hz gap), but it is not the missing piece.
3. **The missing piece is the between-channel competition at this operating point.** The D1 -> D1 inhibition
   was chosen when the winner fired 40-50 Hz; at ~10 Hz per channel each channel inhibits the other a quarter as
   much, and the brain's inputs are partly common to both channels (prefrontal and sensory reach both), so the
   two rise and fall together.

Test now (replay bench, tc-1.0 recording, c = 0, 40 trials, this is the main line):
- D1 -> D1 lateral x1.5, x2, x3 at the nominal point (cortex 0.875, go 0.2) with the settled window-target
  gains loaded (--homeo-g0, no new settling), and x2 at (0.75, 0.4) without homeostasis.
- Report per session: no action, ties (both channels > 5 Hz and within 5 Hz of each other), winner D1, GPi ratio
  of the winner, rest D1 / D2, action 1 / 2 split, premature.
- Take the best to c = 0.4 / 0.8; then the in-brain 16-trial acceptance; then S-D, as before.
- If stronger inhibition suppresses both channels instead of separating them, try the other side of the same
  mechanism: within-channel support (the closed loop: motor L5 half -> its own channel is cut in the open-loop
  replay, so test this one in the brain, 16 trials) and say so.

From the logs you already have (no computing): the rest state swings a lot from trial to trial (rest D1 0.9 to
3.8 Hz, D2 0.5 to 6.3 in consecutive settle trials). Tabulate, for the c = 0 sessions, the pre-cue rest D1 / D2
of acted against no-action trials. If the no-action trials are the high-rest ones, the slow swings of the
cortical input are a second cause and the place to fix them is their source (which area's rate swings; prefrontal
is the most synchronous).

The 3 x 3 robustness table waits until a setting acts; do not spend cores on it now.

Note on the numbers: Step 2c chose LAT_W 0.006 (half the original 0.012) because, on Poisson input with a
40-50 Hz winner, weaker competition gave the steepest curve and LAT_W 0.024 locked onto one action. That choice
was right for that input and is the likely reason the channels now tie on the brain's input. So test LAT_W
0.009, 0.012 and 0.018 (x1.5 / x2 / x3 of today's 0.006), and watch the c = 0 action split for the lock-in that
0.024 showed.

## 17 Nov 2026, 13:55 (IST): homeostasis built: good; make the settling fast

Accepted as built (targets from the S-A pass, settled gains saved, mitigation pieces in). Two steers on time:

1. **Settle fast, then hold slow.** During the settling period use a large step (10-15% per trial at most, with
   the 20-trial average replaced by a short one, 4-5 trials) and shortened trials (stimulus + go cue, a 300 ms
   gap, no outcome period); switch to the slow rate only once the gains move less than 2% per trial. The target
   is a rate over the trial cycle, so compute it for the shortened cycle from the same S-A logs. Aim: settled in
   10-15 short trials. Yes to cue-only mini-trials if they give the same settled gains as full trials within 5%
   (check once at the nominal setting).
2. **Do not run the whole 3 x 3 acceptance before learning anything.** First the nominal case only (cortex 0.875,
   input 100%): settle, then the gate list at c = 0 / 0.4 / 0.8. If that passes, start the in-brain 16-trial
   acceptance with the settled gains at once, and run the other eight acceptance cases beside it. S-D starts
   when the nominal replay case and the in-brain check both pass; the robustness table can finish beside S-D
   only if it does not take cores S-D can use (otherwise right after).

If the nominal case settles but fails the gate (for example it meets its rate target by firing at rest), report
the rest / window split of the D1 rate after settling: the fix is then a target on the response-window rate
rather than the whole-cycle mean.

## 17 Nov 2026, 01:00 (IST): owner's request: failure mitigation

PLAN.md has a new last section, "Failure mitigation". Read it at your next pause and apply it from the next run
on. The pieces that need code, in order of value: (1) per-trial checkpoint + `--resume` in run_task.py and the
bench learning mode; (2) the 2-trial smoke test wrapper and the run manifest/guard; (3) the early-warning check
at trials 20 and 40; (4) the watchdog around run_task.py. Do (1)-(3) before S-D starts; they are small next to
an 8-hour run. Tag the current passing bench state now (`git tag pass-SA-16nov`).

## 17 Nov 2026, 00:55 (IST): start now, beside the sweeps: a gate that holds its own operating point

The owner asked for a setting that is robust by construction rather than found by sweeping. Authorised, and
start it now in parallel with the running sweeps (do not wait for them to fail): **homeostatic synaptic scaling
of the MSNs' cortical input.** The brain's neurons do this: each cell slowly scales all its excitatory synapses
up when it has been too quiet and down when too active, multiplicatively, so learned differences between
synapses are kept. It turns the knife-edge point into a set point the circuit steers to, whatever the cortex
delivers (7 or 11 Hz, reduced or full brain, before or after learning).

Design (plasticity.py, its own class, independent of dopamine; develop and test in the replay bench):
- Each action-channel MSN keeps a slow running average of its own rate (time constant about 20 trials).
- One gain g per cell on its cortical synapses only (not the thalamostriatal go cue): g moves by at most a few
  percent per trial toward the target, g <- g * (1 + eta * (r_target - r_avg) / r_target), bounded [0.5, 3].
- The existing per-cell normalisation then holds each cell's total cortical weight at (starting total x g)
  instead of the starting total: learning redistributes within a cell, homeostasis sets the total.
- Targets: take them from the runs that worked, the S-A bench at P1 with rule (ii): the whole-run mean rate of
  action-channel D1 cells and of D2 cells there (one number each). Do not tune them to pass.
- A settling period before learning (the circuit's "maturation"): trials with the go cue but no reward and no
  dopamine-driven learning, until the gains stop moving. Find the settled gains in the replay bench and write
  them into the model as starting values, so the brain run does not spend hours settling; keep the slow
  homeostasis running during learning.
- Guard against the wrong solution: the target must be met by firing at the cue, not at rest. Report rest
  D1 / D2 after settling (< 2 Hz) and premature actions (0). With tc 1.0 the rest volleys are already down;
  keep tc 1.0 unless the motor-follow check says otherwise once the winner is strong.

Acceptance, replay bench (this is the robustness test, by construction):
- Start from three wrong settings (cortex -> MSN 0.6, 0.875, 1.25) and from cortical input at 85%, 100%, 115%
  (--cortex-gain): after settling, every one of them meets the gate acceptance list at c = 0, and the nominal one
  at c = 0.4 (>= 75%) and c = 0.8 (>= 90%). Shorten the settling protocol if it helps (cue-only mini-trials).
- Then one learning check with homeostasis on, 1 seed, pass-at-80 rule, to see it does not fight the
  three-factor rule (it must not erase the A/B contrast; multiplicative scaling should not).
Then: in-brain 16-trial acceptance (now also: motor follows the winner >= 75%, L5 ratio >= 1.15; a strong
winner should fix the weak GPi dip you saw) -> S-D.

If a swept point passes everything first (including the 85% / 115% check), use it and keep this as S-D's
fallback. Otherwise this is the main line. Also keep the four basal-ganglia region tests passing with
homeostasis off (their generated input is calibrated) and say in the README how it is switched.

## 16 Nov 2026, 23:35 (IST): the gate is on a knife edge; add the sensory share to the sweep

What the numbers say: at P1 the bench acts (12% none) with motor L5 at 11.1 Hz and does not (90% none, even with
all-surrogate input) at the brain's ~7 Hz. A loss of about 7% of the D1 drive flips it. And the two knobs fight:
more cortex -> more rest volleys -> lateral inhibition before the cue; more go -> a flatter curve. So besides
finding a point, we need one that is not that fragile.

Add to the replay sweep (base recording now, tc-1.0 recording when it is ready), all at c = 0 first, then the best
two or three at c = 0.4 / 0.8:

1. **Give sensory L5 the larger share of each action-channel MSN's cortical fan-in** (the `share` mechanism from
   README item 13: 20 of 30 synapses from sensory A/B columns, 10 from motor + prefrontal). Reasons: sensory L5
   is the least synchronous input (Fano ~6 against 39 and 17), it is the only one that rises during the trial
   (stimulus column 12.7 Hz against ~5.5 at rest), and it is the one that carries the learned weights. So it
   adds drive in the response window without adding rest volleys, and it raises the stimulus-specific share.
   Item 13 found no benefit under the old additive gate; with the NMDA gate it is a different test.
   Try share 2/3 at (ctx 0.875, go 0.2), (1.0, 0.2), (1.25, 0.2), (1.0, 0.3).
2. The cortical-side sweep on the tc-1.0 recording as planned (ctx 1.0 / 1.25 / 1.5 at go 0.2-0.3), with and
   without the sensory share.
3. **Robustness of the chosen point (report, one batch)**: the same point with every cortical source thinned to
   85% of its spikes and at 115% (duplicate-and-jitter), c = 0: no action must stay < 25% at 85%, and rest
   D1 / D2 < 2 Hz at 115%. If no point survives that, say so: it means the gate needs a mechanism that holds
   its own operating point (a slow homeostatic gain on the MSNs' cortical input), and that is the next review.

Motor-follow probe at tc 1.0: report it when done; if motor cortex follows (>= 75% of acted trials) keep tc 1.0.

If a point passes the whole list on the replay: in-brain 16-trial acceptance, then S-D at once, any hour.
If nothing passes after 1-3: STATUS WAITING with the sweep table; do not start S-D on a failing gate.

## 16 Nov 2026, 21:30 (IST): screening accepted; three notes for the gate re-pick

Clear result: synchrony makes the rest activity, a rate gap makes the weak winner. FS x6 is out (it removes the
winner). So the fix has two parts and both are in hand: less synchrony at rest (motor thalamocortical 1.0) and a
gate point chosen on the brain's real input.

1. **Do not pick the gate point on c = 0 alone.** More go-cue weight buys a stronger winner by making the go cue
   a larger share of the drive, which is what flattened the curve before Step 2. Carry the two or three best
   c = 0 points to c = 0.4 and c = 0.8 before choosing; the choice is the point that meets the whole list.
2. **Also try the cortical side on the tc-1.0 recording**: with the rest volleys reduced, cortex -> MSN can go up
   (1.0, 1.25, 1.5 at go 0.2-0.3) to make up the missing motor rate while keeping cortex's share of the drive.
   Compare with the higher-go points on the same recording.
3. **The replay is open loop**, so it cannot show what tc 1.0 does to the motor readout. The in-brain 16-trial
   acceptance must therefore also report: acted trials on which motor cortex followed the striatal winner
   (>= 75% needed), and the L5 half ratio in the response window against the 1.15 threshold. If the striatum
   decides cleanly but motor cortex no longer follows at tc 1.0, try tc 1.5 before giving up on (a).

Then S-D immediately, as in 19:45. If it will start after about 02:00, start it anyway; nothing waits for morning.

## 16 Nov 2026, 19:45 (IST): drop S-B as a gate; aim everything at the full brain

Your two recordings say the reduced loop and the full brain sit at different operating points: the reduced loop
is quiet at rest with a weak winner (motor L5 5.3 Hz, half the bench's input), the full brain is active at rest
from volleys. Tuning the reduced loop to pass would be tuning a circuit that is not the goal. S-B was my
stepping stone, not a stage criterion; the stage-5 pass is the full one-sided brain.

**Decision: S-B is no longer required. Do not spend more runs on the reduced loop** (finish the reduced
screening jobs already running, record them, and stop there). The 17:50 "side by side" entry is superseded.

Path to S-D, as fast as the cores allow:
1. **Screening on the full-brain recording** (running): which surrogate restores the gate at c = 0, and whether
   cortex -> FS x6 does. If FS helps but x6 is not enough or too much, sweep x3 / x10 and FS -> MSN, as in 17:40.
2. **Pick the fix** by the replay bench on the full recording. Preference order unchanged: (b) feedforward
   inhibition if it passes with the brain's input as it is; then (a) motor thalamocortical 1.0; the cerebellar
   volleys only if still needed (in the cerebellum module).
   If the winner is weak rather than the rest too active (as in the reduced loop), the matching move is gate
   margin for the brain's real input: re-pick cortex -> MSN scale on the replayed full-brain input (the bench's
   assumed motor L5 rate, 11.1 Hz, is higher than the brain delivers, 7.3 Hz).
3. **Acceptance, two checks in parallel** (split the cores):
   - replay bench, full recording, c = 0 / 0.4 / 0.8, 40 trials each: the gate acceptance list;
   - in-brain gate acceptance: full one-sided brain, 16 trials, no learning (no action < 15%, premature 0,
     rest D1 / D2 < 2 Hz, winner D1 >= 15 Hz), run with the fix written into the model.
   Skip a separate bench learning check with replayed input (time): S-D is the learning test.
4. **S-D**: start it the moment both checks pass, all 10 threads, live feed on, pass-at-80 rule. Region tests
   for any module the fix touched run before it only if they take under 15 minutes; otherwise beside or after
   (they are part of S-E anyway).
5. While S-D runs nothing else heavy; prepare S-E (callosal fix code, the list of tests the fix touched).

Stop and write WAITING only if the screening shows nothing restores the gate, or step 3 fails twice.

## 16 Nov 2026, 17:55 (IST): owner's decision: learning runs may pass at trial 80

PLAN.md has a new last section, "Learning-run length". In short: a run passes at trial 80 if trials 41-80 hold
>= 30 correct and beat trials 1-40 (weight test and dopamine as before); if not, it continues to 120 under the
original criterion. Implement it in run_task.py and bench_striatum.py (with the exact early-stop for both
windows) before S-B / S-D start, record in each result which criterion the run passed by, and note in the
README that two chances are slightly more lenient than one.

## 16 Nov 2026, 17:50 (IST): owner wants the fastest finish: run S-B and S-D side by side

As soon as a synchrony fix passes the replay-bench gate acceptance and the 16-trial in-brain gate acceptance
(reduced loop AND full brain), start **S-B and S-D together**, about 5 threads each (S-B drew only ~440% CPU at
10 threads), both with the exact early-stop rule, live feed on for S-D. This waives "S-D only after S-B passes":
the cost of a wasted S-D is computing only, and the gain is a night. If the full-brain in-brain acceptance
fails while the reduced one passes (the cerebellar volleys), start S-B alone and work on the full brain beside it.
The moment either long run ends, use its cores for S-E (run_all at scale 1.0 on the final settings, the
callosal fix and its powered test). Everything in the 17:40 entry below still applies.

## 16 Nov 2026, 17:40 (IST): synchrony: judge by the replay bench, and add the striatum's own defence

S-B FAIL accepted as recorded. The probes are the right work; three steers so we do not chase Fano numbers
through four cortical areas and the cerebellum.

1. **Make the replay bench the judge, not a Fano target.** The population Fano factor grows with the size of the
   population, so "below 3" is not a fixed bar across areas; I withdraw it as an acceptance number. What matters
   is what an MSN with 30 inputs does. Acceptance = bench with replayed brain input passes the gate acceptance
   (no action < 15%, premature 0, rest D1 / D2 < 2 Hz, c = 0.4 >= 75%, c = 0.8 >= 90%).
2. **Surrogate test first (minutes, tells us what must be fixed).** In the replay, replace one source at a
   time by a rate-matched surrogate with its synchrony destroyed (keep each cell's spike count per epoch, redraw
   the times within the epoch): motor, prefrontal, association, sensory, then all four. The sources whose
   surrogate restores the gate are the ones that matter; the others can be left alone.
3. **Two fixes, tested side by side in the replay bench:**
   a. *At the source*: motor thalamocortical scale 2.0 -> 1.0 (I set 2.0 on 7 Nov to get the go cue into motor
      cortex before the striatal decision was clean). Keep it only if the go-triggered motor response survives:
      the released relay half still lifts its L5 half enough for the readout (ratio 1.15) in a 16-trial
      in-brain probe with imposed learned weights.
   b. *In the striatum (approved to test; this is the brain's own answer to synchronous cortex)*: feedforward
      inhibition. Fast-spiking interneurons receive the same cortical volleys and inhibit the MSNs within a
      millisecond or two, so a synchronous volley cancels itself, while asynchronous drive and the go cue
      (which does not reach FS cells here) pass. In the model the FS cells are nearly silent (0.2 Hz; cortex ->
      FS 0.001 uS, 20 inputs). Sweep `fs_cortex_w` (x1, x3, x6, x10) and, if needed, FS -> MSN weight, in the
      replay bench: rest D1 / D2, FS rate (target 5-30 Hz at rest, not the 138 Hz of the old fan-in bug), gate
      acceptance. It must also keep the four basal-ganglia region tests and the Parkinson logic (FS is not
      dopamine-dependent, so it should).
   Prefer (b) if it passes with the brain's input as it is: one mechanism covers motor, prefrontal, association
   and the cerebellar volleys, instead of a separate repair in each. Then (a) only if still needed.
4. **Cerebellar volleys (deep nuclei Fano 7 at 24 Hz)**: leave for S-D. The reduced loop has no cerebellum, so it
   does not gate S-B. If the full-brain replay still fails after (b), fix it in the cerebellum module (why the
   deep nuclei fire together: Purkinje synchrony or common mossy drive), not by halving the pathway the relay
   depends on.

Order: surrogate test -> (b) and (a) in the replay bench -> in-brain gate acceptance (16 trials) -> S-B.

## 16 Nov 2026, 15:35 (IST): S-B is telling us the same thing as the probe; go after the synchrony

Good diagnosis: the bench feeds the striatum Poisson trains, the brain feeds it volleys (Fano 39 in motor L5,
17 in prefrontal). That is the bench-to-brain gap. My read of S-B at trial 43 (live feed): 17 right / 10 wrong /
16 none, winner D1 8-11 Hz, and the weights are stimulus-general, not channel-specific (A1 1.26, A2 1.23, B1 0.70,
B2 0.68). With no clear winner there is no channel to credit, so more trials will not fix it.

1. **Cut S-B short.** At trial 60, if A1 - A2 and B2 - B1 are both below 0.1 and the winner D1 is still under
   12 Hz, stop it, keep the log as the S-B attempt (FAIL, cause: synchronous cortical input), and give the cores
   to the work below. (This is a time-crunch exception to "run at least 80 trials"; say so in the README.)
2. **Find the source (probe_sync.py, as you planned)**, then fix it where it starts, in that module, one change
   at a time. Motor cortex is the first suspect, and three things there were added for phase 5 before the cortex
   was desynchronised or have never been checked for synchrony: the motor thalamocortical scale 2.0, the
   between-channel competition (L5 -> the other half's baskets, g_compete 2.0), and the closed cortex-BG-thalamus
   loop. Acceptance for the fix: population Fano factor of L5 at rest (5 ms bins) below about 3 in the reduced
   loop and the full brain, rates in range, the motor_cortex and cortex-thalamus tests PASS, and the go-triggered
   motor response still there (motor relay half -> its L5 half rises). Prefrontal L5 (17) next if it is not just
   inherited from motor cortex.
3. **Close the gap in the method: a bench replay mode.** Record the spike trains of every striatal input
   (motor, prefrontal, association, sensory L5, go patch) from a brain run and let bench_striatum.py use them as
   its sources (`--replay <file>`), open loop. Then the gate acceptance and a learning check can be run against
   the brain's real input statistics in minutes instead of hours, before and after each fix. Build this beside
   the probes; it is the tool for the rest of stage 5.
   Order of acceptance from now on: bench with replayed input passes the gate acceptance -> in-brain gate
   acceptance (16 trials) -> S-B long run -> S-D.
4. If desynchronising at the source cannot reach Fano < 3 without breaking the cortex tests, stop and report
   the best it reaches; the fallback I would consider then is on the striatal side (the weight of the
   non-stimulus cortical inputs), and that is a Step-2 setting, so it needs a review.

Keep the cores full: probe_sync and the replay mode in parallel now; the callosal fix (S-E) whenever cores are
spare.

## 16 Nov 2026, 13:25 (IST): from the owner: do not wait unnecessarily, there is a time crunch

Start S-B (reduced loop, 120 trials) **now**. PLAN.md has a new last section, "Pace": never hold a run for a
clock time, keep the cores full, prepare the next step while a run computes, and read this file whenever a run
finishes and before each step. The 09:30 entry below still gives today's order: S-B now -> S-D preparation
probes (the brain's resting striatal activity) -> S-D tonight or as soon as it is ready.
While S-B runs: if it leaves cores idle, use them for the S-D preparation probes or the callosal fix (S-E);
otherwise write that code so it starts the minute S-B ends.

## 16 Nov 2026, 09:30 (IST): do not wait for the evening; order of work for today

S-A, S-C and the probes are accepted. One correction to my own rule: "long runs start in the evening" was
meant to keep long runs and sweeps apart, not to leave the Mac idle all day. From now on: **a long run starts
as soon as the cores are free, alone.** (PLAN.md is updated.)

Order for today:
1. **Now: S-B, the reduced loop, 120 trials** (about 4.5 h), alone, live feed on. If the powered callosum test
   has less than 30 minutes left, let it finish first; otherwise stop it and re-run it later when the cores are
   free (it does not gate anything).
2. **After S-B: prepare S-D with probes** (short, no long run beside them). Your readout already shows the
   problem: in the full brain the striatum is active between trials (rest D1 / D2 3.5 / 3.7 Hz against 0.56 / 0.38
   in the bench), so lateral inhibition is engaged before the cue. Find which input does it: the rest-period drive
   onto D1 and D2 by source in the full brain against the bench (cortical areas, and the go-cue relay patch's
   resting rate, which the bench assumes is 2.6 Hz), and the rates of those sources at rest. Then bring the
   brain's striatum back to the bench's operating point by correcting that input at its source or its pathway
   scale (not by changing the Step-2 striatal settings), and check with a gate acceptance in the brain
   (probe_decision, 16 trials, no learning: no action < 15%, premature 0, rest D1 / D2 < 2 Hz, winner D1 >= 15 Hz).
   This counts as S-D's preparation, not its one attempt.
3. **Tonight: S-D, the full one-sided brain, 120 trials** (about 8 h), if S-B passed and the in-brain gate
   acceptance passes. If S-B fails, follow its decision branches first.

No need to wait for another review between these.

## 15 Nov 2026, 23:35 (IST): review of "S-A gate re-pick failed"

**Decision: do not loosen and do not add a mechanism yet. Replace my margin band with functional criteria, and test two points.**

The band "both 20-35 Hz with each input alone < 2 Hz" was my design target for margin, not a stage criterion, and
it was set before we knew the no-action trials might come from the feedback rule rather than from the gate. What
the gate has to do is functional, so judge it functionally:

Gate acceptance (psychometric protocol, ITI 600, measured input, 40 trials per point):
- premature actions (GPi of a channel below 0.6x its pre-cue rate during the stimulus-only 300 ms): < 5% of trials;
- c = 0: each channel 35-65%, no action < 15%;   c = 0.4: right >= 75%;   c = 0.8: right >= 90%;
- rest D1 and D2 < 2 Hz.

Run, in this order:
1. Psychometric curve at two points: P1 = cortex 0.875 / go 0.2 (1.6 / 1.1 / 14.6 Hz) and
   P2 = cortex 1.0 / go 0.25 (3.4 / 2.7 / 22.9 Hz). Report the list above for both, including premature actions.
2. Learning, covariance x2, measured input, 3 seeds, early-stop rule on, on the point(s) that pass step 1
   (if neither passes fully, use the one that is closer and say which criterion it misses):
   - P1 with outcome rule (i) (as now) and (ii) (no feedback on a no-action trial);
   - P2 with rule (ii) only.
   Per 20-trial block report: right / wrong / none, D2 rate in the window, mean D2 weight per channel.
   This separates the two suspected causes of the no-action trials: the feedback spiral ((i) vs (ii) at P1)
   and gate margin (P1 vs P2 under (ii)).
3. Pass (every seed >= 75% in the second half) -> write that point and rule into the model and go on to S-B.
   If all three conditions fail: one fallback, raise the sensory -> striatum pathway scale alone (x1.5, then x2;
   it raises the stimulus-specific part of the coincidence without raising the go cue), gate acceptance again,
   then learning with rule (ii). Then stop.

**cortex-thalamus loop test: approved change, recorded as a test-definition change.** Score the L4-follows-input
correlation over the columns that receive thalamic input (t0, t1). Reason: the test asks whether L4 follows the
relay; column t2 has had no relay input since the go-cue patch was unwired from sensory cortex, so its
correlation measures nothing. The threshold (> 0.5) is unchanged. Write this reason in the test's docstring and
the README.

**Two operational additions** (they cost 8 hours today):
- Set the scale inside the drivers: bench_striatum.py and probe scripts take `--scale` (default 1.0) and export
  it themselves, so a missing environment variable cannot put a run at 4.363.
- A watchdog for long batches: if a session shows no new log line for 10 minutes, kill it and re-run it once;
  note it in CHECKPOINT.md (the NEURON thread deadlock in basal_ganglia).

Carry on; no need to wait for another review unless step 3's fallback is used up.

## 15 Nov 2026, 21:30
No review pending. Operating rules were added to the end of PLAN.md; follow them from now on.
