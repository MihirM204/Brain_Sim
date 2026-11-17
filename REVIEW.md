# Reviews from the strategy chat (newest first)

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
