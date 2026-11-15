STATUS: CONTINUING S-A (gate re-pick with measured sensory input: gate map running, then psychometric at ITI 600)

# Checkpoint log (newest first)

## 15 Nov 2026, 21:55: t2 -> t2 removed, regression at scale 1.0
- connectome: no go-cue patch (t2) -> sensory column pathway (decision (b), accepted response-window L5 ratio 2.43).
- `run_all.py --scale 1.0 --quick`: 31/31 PASS (basal_ganglia first hung 3.6 h in a NEURON thread deadlock, 0% CPU;
  killed, re-run alone: PASS, 766 s).
- `--only cortex-thalamus`: FAIL, explained by the removal: L4 corr with input 0.50 (needs > 0.5; 0.62 before).
  Per column: t0 0.56, t1 0.48, t2 -0.08 (t2 has no thalamic input now), t0+t1 0.57. Relay unchanged (corr 0.98,
  burst 0.06, contrast 3.71 vs 3.93). Test left as is (scoring only t0+t1 would change what it measures).
  Open question for review: score L4 over the columns that receive thalamic input, or keep as a known FAIL?
- Bench: exact early-stop rule for learning runs (PLAN operating rules), on by default; checked on synthetic outcomes.
