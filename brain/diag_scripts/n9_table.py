"""Writes results/diag/N9_volleys.txt from the N9_*.out files (one JSON line each)."""
import glob, json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = os.path.join(HERE, "results", "diag")
order = ["cal", "cal_bs", "cal_ar135", "cal_gpi40", "cal_bg", "cal_bgbs", "cal_bgbscbpf", "base", "base_s2", "base_inputs",
         "a_ret0.25", "b_l6ret0", "c_l6rel0", "d_tc1", "d_tc0", "e_relret0", "f_arousal1.1", "g_rec0.5", "h_callosal0",
         "i_gpi_gen", "j_deep_gen", "k_both_gen"]
rows = {}
for p in glob.glob(os.path.join(O, "N9_*.out")):
    for ln in open(p):
        if ln.startswith("N9 {"):
            d = json.loads(ln[3:]); rows[os.path.basename(p)[3:-4]] = d
L = ["N9 (review 20 Nov 2026, 01:45): waking volleys of motor thalamus. 6 s, dt 0.05, scale 1.0, one side, rates over 0.5-6 s.",
     "Base assembly = thalamus + motor_cortex + basal_ganglia + brainstem + cerebellum (the cal_* rows are the calibration steps).",
     "Brain target: relay 4.6 Hz, L5 6.5, relay CV 1.13 (50 ms) / 0.34 (400 ms), relay-L5 r 0.9. count = the CV from spike counting alone.",
     "", f"{'run':<14}{'relay':>7}{'L5':>6}{'Ret':>6}{'CV50':>6}{'(cnt)':>6}{'CV400':>7}{'(cnt)':>6}{'r rel-L5':>9}{'peak':>6}"
     f"{'GPi cv400':>10}{'r':>6}{'deep cv400':>11}{'r':>6}{'pont cv400':>11}{'r':>6}   options"]
for k in order + sorted(set(rows) - set(order)):
    if k not in rows:
        continue
    d = rows[k]
    f = lambda q: f"{d[q]:.2f}" if q in d else "-"
    L.append(f"{k:<14}{d['relay']:>7.2f}{d['l5']:>6.2f}{d['reticular']:>6.1f}{d['cv50']:>6.2f}{d['cv50_count']:>6.2f}{d['cv400']:>7.2f}"
             f"{d['cv400_count']:>6.2f}{d['corr_relay_l5']:>9.2f}{d['peak_hz']:>6.1f}{f('gpi_cv400'):>10}{f('gpi_r_relay'):>6}"
             f"{f('deep_cv400'):>11}{f('deep_r_relay'):>6}{f('pontine_cv400'):>11}{f('pontine_r_relay'):>6}   "
             f"{'+'.join(m for m in d.get('modules', []) if m not in ('thalamus', 'motor_cortex')) or '-'}; {d['options']}"
             + (f"; arousal {d['arousal']}" if d.get("arousal") is not None else ""))
open(os.path.join(O, "N9_volleys.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
